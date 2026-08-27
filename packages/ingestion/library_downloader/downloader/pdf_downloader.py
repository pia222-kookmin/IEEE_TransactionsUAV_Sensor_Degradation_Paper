import os
import re
import time
import logging
from typing import List, Optional
from pathlib import Path

import requests
from tqdm import tqdm
try:
    from tenacity import retry, stop_after_attempt, wait_fixed
except ImportError:
    retry = None

try:
    from database.models import PaperMetadata
except ImportError:
    from ..database.models import PaperMetadata

logger = logging.getLogger(__name__)

class PDFDownloader:
    def __init__(self, config: dict, session: requests.Session, db_manager):
        self.config = config
        self.session = session
        self.db_manager = db_manager
        
        self.download_config = self.config.get("download", {})
        self.pdf_save_dir = Path(self.download_config.get("pdf_save_dir", "papers"))
        self.category_dirs = self.download_config.get("category_dirs", {})
        
        self.delay = self.download_config.get("delay_between_papers", 5)
        self.timeout = self.download_config.get("timeout", 60)
        self.retry_count = self.download_config.get("retry_count", 3)
        self.retry_delay = self.download_config.get("retry_delay", 10)

    def download_paper(self, paper: PaperMetadata) -> bool:
        """
        Download a single paper's PDF.
        """
        try:
            save_path = self._get_save_path(paper)
            
            # If already downloaded, skip
            if os.path.exists(save_path) and self._verify_pdf(save_path):
                logger.info(f"PDF already exists for {paper.title}")
                paper.download_status = "SUCCESS"
                paper.local_path = save_path
                if self.db_manager:
                    self.db_manager.update_paper(paper)
                return True

            pdf_url = self._construct_pdf_url(paper)
            if not pdf_url:
                logger.warning(f"Could not construct PDF URL for {paper.title}")
                paper.download_status = "FAILED: No URL"
                if self.db_manager:
                    self.db_manager.update_paper(paper)
                return False

            # Referer 및 브라우저 헤더 구성 (IEEE HTTP 418 방지)
            custom_headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "application/pdf,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
                "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "same-origin",
            }
            
            # IEEE 논문의 경우 먼저 document/{arnumber} 페이지를 1차 방문하여 세션 쿠키 갱신
            source_db = getattr(paper, 'source_db', '').lower()
            if source_db == 'ieee' and paper.url and self.config.get("use_proxy", True):
                doc_proxy_url = self._build_proxy_url(paper.url) if hasattr(self, '_build_proxy_url') else paper.url
                if not doc_proxy_url.startswith("https://ieeexplore-ieee-org-ssl"):
                    doc_proxy_url = re.sub(r'https://ieeexplore\.ieee\.org', 'https://ieeexplore-ieee-org-ssl.proxy.kookmin.ac.kr', paper.url)
                try:
                    self.session.get(doc_proxy_url, headers=custom_headers, timeout=self.timeout)
                except Exception as doc_err:
                    logger.debug(f"Document page pre-fetch error: {doc_err}")

            logger.info(f"Downloading PDF for {paper.title} from {pdf_url}")
            
            response = None
            for attempt in range(self.retry_count):
                try:
                    response = self.session.get(
                        pdf_url, 
                        headers=custom_headers, 
                        timeout=self.timeout, 
                        stream=True,
                        allow_redirects=True
                    )
                    response.raise_for_status()
                    break
                except Exception as e:
                    logger.warning(f"Attempt {attempt + 1} failed for {pdf_url}: {e}")
                    if attempt < self.retry_count - 1:
                        time.sleep(self.retry_delay)
            
            if not response or response.status_code != 200:
                logger.error(f"Failed to download {paper.title} after retries.")
                paper.download_status = "FAILED: Request Error"
                if self.db_manager:
                    self.db_manager.update_paper(paper)
                return False

            # Ensure directory exists
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            
            with open(save_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            # 4. Verify it's actually a PDF (check magic bytes %PDF)
            if not self._verify_pdf(save_path):
                # HTML 뷰어 페이지(stamp.jsp 등)인 경우 내부 iframe/embed에서 실제 PDF 링크 파싱 시도
                try:
                    with open(save_path, 'r', encoding='utf-8', errors='ignore') as f:
                        html_content = f.read()
                    
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(html_content, "html.parser")
                    real_pdf_link = None

                    # iframe 또는 embed 태그 찾기
                    iframe = soup.find("iframe") or soup.find("embed")
                    if iframe and iframe.get("src"):
                        real_pdf_link = iframe["src"]
                    elif "stampPDF/getPDF.jsp" in html_content:
                        match = re.search(r'src=["\']([^"\']*stampPDF[^\'"]*)["\']', html_content)
                        if match:
                            real_pdf_link = match.group(1)

                    if real_pdf_link:
                        if real_pdf_link.startswith("/"):
                            # 프록시 도메인 결합
                            domain_match = re.match(r'(https://[^/]+)', pdf_url)
                            base = domain_match.group(1) if domain_match else "https://ieeexplore-ieee-org-ssl.proxy.kookmin.ac.kr"
                            real_pdf_link = base + real_pdf_link
                        
                        logger.info(f"HTML 뷰어 감지! 실제 PDF 링크로 2차 다운로드 시도: {real_pdf_link}")
                        custom_headers["Referer"] = pdf_url
                        resp2 = self.session.get(real_pdf_link, headers=custom_headers, timeout=self.timeout, stream=True)
                        if resp2.status_code == 200:
                            with open(save_path, 'wb') as f:
                                for chunk in resp2.iter_content(chunk_size=8192):
                                    f.write(chunk)

                except Exception as parse_err:
                    logger.debug(f"HTML 파싱 실패: {parse_err}")

            # 최종 PDF 검증
            if not self._verify_pdf(save_path):
                content_preview = ""
                try:
                    with open(save_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content_preview = f.read(300).replace('\n', ' ')
                except Exception:
                    pass
                logger.error(f"Downloaded file for {paper.title} is not a valid PDF. Content preview: {content_preview}")
                if os.path.exists(save_path):
                    os.remove(save_path)
                paper.download_status = "FAILED: Invalid PDF"
                if self.db_manager:
                    self.db_manager.update_paper(paper)
                return False
                
            # 5. Update paper.download_status and paper.local_path in DB
            paper.download_status = "SUCCESS"
            paper.local_path = save_path
            if self.db_manager:
                self.db_manager.update_paper(paper)
            
            logger.info(f"Successfully downloaded {paper.title} to {save_path}")
            return True
            
        except Exception as e:
            logger.exception(f"Unexpected error downloading {paper.title}: {e}")
            paper.download_status = f"FAILED: {str(e)}"
            if self.db_manager:
                self.db_manager.update_paper(paper)
            return False

    def download_batch(self, papers: List[PaperMetadata], progress_callback=None) -> dict:
        """
        Download multiple papers with progress tracking.
        Returns stats: {downloaded: N, failed: N, skipped: N}
        Uses delay between downloads from config.
        Shows tqdm progress bar.
        """
        stats = {"downloaded": 0, "failed": 0, "skipped": 0}
        
        for paper in tqdm(papers, desc="Downloading papers"):
            if paper.download_status == "SUCCESS" and paper.local_path and os.path.exists(paper.local_path):
                stats["skipped"] += 1
                continue
                
            success = self.download_paper(paper)
            if success:
                stats["downloaded"] += 1
            else:
                stats["failed"] += 1
                
            if progress_callback:
                progress_callback(stats)
                
            time.sleep(self.delay)
            
        return stats

    def _get_save_path(self, paper: PaperMetadata) -> str:
        """
        Generate save path: papers/{category_dir}/{first_author}_{year}_{short_title}.pdf
        Sanitize filename (remove special chars).
        Create directory if not exists.
        """
        category = getattr(paper, 'category', 'other')
        cat_dir = self.category_dirs.get(category, category)
        
        # Extract first author
        first_author = "Unknown"
        if paper.authors:
            first_author = paper.authors.split(",")[0].strip()
            first_author = self._sanitize_filename(first_author.split()[0])
            
        year = getattr(paper, 'year', '0000')
        if not year:
            year = '0000'
            
        short_title = self._sanitize_filename(paper.title)[:50]
        
        filename = f"{first_author}_{year}_{short_title}.pdf"
        
        return str(self.pdf_save_dir / cat_dir / filename)

    def _verify_pdf(self, filepath: str) -> bool:
        """
        Check if downloaded file is actually a PDF.
        Read first 5 bytes and check for %PDF- magic bytes.
        """
        if not os.path.exists(filepath):
            return False
        try:
            with open(filepath, 'rb') as f:
                header = f.read(5)
                return header == b'%PDF-'
        except Exception as e:
            logger.error(f"Error verifying PDF {filepath}: {e}")
            return False

    def _construct_pdf_url(self, paper: PaperMetadata) -> Optional[str]:
        """
        Try to construct PDF URL from DOI or article URL.
        """
        if getattr(paper, 'pdf_url', None) and paper.pdf_url.startswith("http"):
            return paper.pdf_url
            
        source_db = getattr(paper, 'source_db', '').lower()
        doi = getattr(paper, 'doi', '')
        url = getattr(paper, 'url', '')
        
        if source_db == 'ieee':
            arnumber = None
            if url:
                match = re.search(r'document/(\d+)', url) or re.search(r'arnumber=(\d+)', url)
                if match:
                    arnumber = match.group(1)
            elif doi:
                match = re.search(r'10\.1109/.*\.(\d+)', doi)
                if match:
                    arnumber = match.group(1)
            
            if arnumber:
                base_url = "https://ieeexplore-ieee-org-ssl.proxy.kookmin.ac.kr" if self.config.get("use_proxy", True) else "https://ieeexplore.ieee.org"
                return f"{base_url}/stampPDF/getPDF.jsp?arnumber={arnumber}"
                
        elif source_db == 'sciencedirect' and url:
            match = re.search(r'pii/([A-zA-Z0-9]+)', url)
            if match:
                pii = match.group(1)
                base_url = "https://www-sciencedirect-com-ssl.proxy.kookmin.ac.kr" if self.config.get("use_proxy", True) else "https://www.sciencedirect.com"
                return f"{base_url}/science/article/pii/{pii}/pdfft"
                
        elif source_db == 'springer' and doi:
            base_url = "https://link-springer-com-ssl.proxy.kookmin.ac.kr" if self.config.get("use_proxy", True) else "https://link.springer.com"
            return f"{base_url}/content/pdf/{doi}.pdf"
            
        return url if url else None

    def _sanitize_filename(self, name: str) -> str:
        """
        Remove/replace characters not allowed in Windows filenames.
        Truncate to reasonable length.
        """
        if not name:
            return "unknown"
        name = re.sub(r'[\\/*?:"<>|]', "", name)
        name = name.replace('\n', ' ').replace('\r', '')
        name = re.sub(r'\s+', ' ', name).strip()
        return name
