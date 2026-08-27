"""Asynchronous Parallel PDF Fetcher with Rate Limiting & Checkpointing (Phase 8)."""

from __future__ import annotations

import asyncio
import os
import ssl
from typing import List, Optional
import aiohttp
import requests

from packages.batch.models import BatchPaperItem


class AsyncPdfFetcher:
    """Handles high-throughput, rate-limited, idempotent PDF downloads."""

    def __init__(self, download_dir: str = "data/raw/pdfs"):
        self.download_dir = download_dir
        os.makedirs(self.download_dir, exist_ok=True)
        self._lib_session = None
        try:
            from packages.ingestion.library_downloader.downloader.session_manager import SessionManager
            self._lib_session = SessionManager({}).get_session()
        except Exception:
            self._lib_session = None

    async def _download_single_pdf(
        self,
        session: aiohttp.ClientSession,
        semaphore: asyncio.Semaphore,
        paper: BatchPaperItem,
    ) -> BatchPaperItem:
        """Downloads a single PDF with concurrency control and local caching."""
        target_path = os.path.join(self.download_dir, f"{paper.paper_id}.pdf")
        paper.local_pdf_path = target_path

        # Check existing cache (idempotency)
        if os.path.exists(target_path) and os.path.getsize(target_path) > 1024:
            paper.download_status = "cached"
            return paper

        # [Phase 15] Institutional Library Proxy & Chrome Profile Integration
        if self._lib_session and paper.pdf_url:
            try:
                r = self._lib_session.get(paper.pdf_url, timeout=15)
                if r.status_code == 200 and len(r.content) > 2048:
                    with open(target_path, "wb") as f:
                        f.write(r.content)
                    paper.download_status = "downloaded"
                    return paper
            except Exception:
                pass

        if not paper.pdf_url:
            paper.download_status = "failed"
            paper.error_message = "No remote PDF URL provided"
            return paper

        async with semaphore:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "application/pdf,application/xhtml+xml,text/html;q=0.9,*/*;q=0.8",
            }
            try:
                # SSL context ignoring self-signed errors
                ssl_context = ssl.create_default_context()
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE

                async with session.get(paper.pdf_url, headers=headers, ssl=ssl_context, timeout=aiohttp.ClientTimeout(total=25)) as resp:
                    if resp.status == 200:
                        content = await resp.read()
                        if len(content) > 1024:
                            with open(target_path, "wb") as f:
                                f.write(content)
                            paper.download_status = "downloaded"
                        else:
                            paper.download_status = "failed"
                            paper.error_message = "Downloaded content too small or empty"
                    else:
                        paper.download_status = "failed"
                        paper.error_message = f"HTTP {resp.status}"
            except Exception as e:
                paper.download_status = "failed"
                paper.error_message = f"Download error: {str(e)}"

        return paper

    async def download_papers_async(
        self,
        papers: List[BatchPaperItem],
        max_concurrency: int = 5,
    ) -> List[BatchPaperItem]:
        """Runs concurrent downloads across all candidate papers with live terminal progress."""
        semaphore = asyncio.Semaphore(max_concurrency)
        connector = aiohttp.TCPConnector(limit=max_concurrency * 2, ssl=False)
        total = len(papers)
        completed_count = 0

        async def _tracked_download(session, sem, p, idx):
            nonlocal completed_count
            res = await self._download_single_pdf(session, sem, p)
            completed_count += 1
            if completed_count % 5 == 0 or completed_count == total or completed_count <= 5:
                pct = (completed_count / max(1, total)) * 100.0
                print(f"    - [PDF Downloader] [{completed_count}/{total}] ({pct:.1f}%) Status: {res.download_status.upper()} -> '{res.title[:35]}...'", flush=True)
            return res

        async with aiohttp.ClientSession(connector=connector) as session:
            tasks = [_tracked_download(session, semaphore, p, i) for i, p in enumerate(papers)]
            results = await asyncio.gather(*tasks, return_exceptions=False)
            return results

    def download_batch_sync(
        self,
        papers: List[BatchPaperItem],
        max_concurrency: int = 5,
    ) -> List[BatchPaperItem]:
        """Synchronous wrapper for async download execution."""
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        if loop.is_closed():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        if loop.is_running():
            try:
                import nest_asyncio
                nest_asyncio.apply()
            except ImportError:
                pass

        return loop.run_until_complete(self.download_papers_async(papers, max_concurrency))

    def scan_and_redownload_mock_pdfs(self, max_papers: int = 50, purge_invalid: bool = True) -> dict:
        """Scans local raw PDF storage for mock stubs and redownloads real PDFs via Kookmin Library Proxy.
        If purge_invalid is True, mock/stub PDFs that cannot be downloaded or have no URL are deleted."""
        import glob
        import json
        import os
        import yaml
        import requests
        import re
        import urllib.parse
        from packages.ingestion.library_downloader.downloader.session_manager import SessionManager

        pdf_files = glob.glob(os.path.join(self.download_dir, "*.pdf"))
        mock_candidates = []

        for p in pdf_files:
            try:
                size = os.path.getsize(p)
                if size < 2048:
                    with open(p, "rb") as f:
                        header = f.read(128)
                    if b"Mock PDF Content" in header or b"Fallback Paper Stub" in header or size < 1024:
                        paper_id = os.path.splitext(os.path.basename(p))[0]
                        mock_candidates.append((paper_id, p))
            except Exception:
                continue

        total_mocks = len(mock_candidates)
        print(f"[*] Identified {total_mocks} Mock/Stub PDFs in '{self.download_dir}' requiring real full-text download.", flush=True)

        if not mock_candidates:
            return {"total_mocks": 0, "redownloaded": 0, "failed": 0, "deleted": 0}

        # Initialize Kookmin Univ Library Session
        cfg_path = "packages/ingestion/library_downloader/config/settings.yaml"
        sess = None
        cookie_str = os.environ.get("LIBRARY_COOKIE", "")
        cookie_file = "data/library_cookie.txt"
        if os.path.exists(cookie_file):
            try:
                with open(cookie_file, "r", encoding="utf-8") as f:
                    cookie_str = f.read().strip()
            except Exception:
                pass

        if cookie_str:
            sess = requests.Session()
            sess.headers.update({
                "Cookie": cookie_str,
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Referer": "https://proxy.kookmin.ac.kr/",
            })
            print(f"[+] Loaded Registered Kookmin Library Authentication Cookie.", flush=True)
        elif os.path.exists(cfg_path):
            with open(cfg_path, "r", encoding="utf-8") as f:
                cfg = yaml.safe_load(f)
            sess_mgr = SessionManager(cfg)
            sess = sess_mgr.get_session()

        # Build mapping from batch runs
        paper_meta = {}
        for bf in glob.glob("data/batch_runs/*.json"):
            try:
                with open(bf, "r", encoding="utf-8") as f:
                    bd = json.load(f)
                for item in bd.get("papers", []):
                    pid = item.get("paper_id")
                    if pid:
                        paper_meta[pid] = item
            except Exception:
                pass

        redownloaded_count = 0
        failed_count = 0
        deleted_count = 0

        target_list = mock_candidates if max_papers <= 0 else mock_candidates[:max_papers]
        print(f"[*] Starting Real Full-Text PDF Download for {len(target_list)} papers via Library Proxy...", flush=True)

        def _resolve_real_url(title: str, doi: str = None) -> str:
            """Resolves actual IEEE or Publisher URL via CrossRef / Semantic Scholar if missing."""
            try:
                q = urllib.parse.quote(title)
                c_url = f"https://api.crossref.org/works?query.title={q}&rows=1"
                r = requests.get(c_url, timeout=5, headers={"User-Agent": "AIResearchHarness/1.0 (mailto:research@kookmin.ac.kr)"})
                if r.status_code == 200:
                    items = r.json().get("message", {}).get("items", [])
                    if items:
                        item = items[0]
                        resource_url = item.get("resource", {}).get("primary", {}).get("URL")
                        if resource_url:
                            return resource_url
                        item_doi = item.get("DOI")
                        if item_doi:
                            return f"https://doi.org/{item_doi}"
            except Exception:
                pass
            return ""

        def _to_kookmin_proxy_url(raw_url: str) -> str:
            if not raw_url:
                return ""
            if "doi.org" in raw_url:
                return raw_url.replace("https://doi.org", "https://doi-org-ssl.proxy.kookmin.ac.kr")
            if "ieeexplore.ieee.org" in raw_url:
                p_url = raw_url.replace("https://ieeexplore.ieee.org", "https://ieeexplore-ieee-org-ssl.proxy.kookmin.ac.kr")
                p_url = p_url.replace("http://ieeexplore.ieee.org", "https://ieeexplore-ieee-org-ssl.proxy.kookmin.ac.kr")
                return p_url
            return ""

        for idx, (paper_id, file_path) in enumerate(target_list, start=1):
            meta = paper_meta.get(paper_id, {})
            title = meta.get("title", paper_id)
            raw_url = meta.get("pdf_url") or meta.get("url") or ""

            if not raw_url or "mock" in raw_url.lower():
                raw_url = _resolve_real_url(title, meta.get("doi"))

            proxy_url = _to_kookmin_proxy_url(raw_url)

            print(f"[{idx}/{len(target_list)}] Downloading via Library Proxy: '{title[:35]}...' ", end="", flush=True)

            success = False
            req_session = sess or requests.Session()
            req_session.headers.update({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Referer": "https://proxy.kookmin.ac.kr/",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/pdf,*/*;q=0.8",
            })

            for candidate_url in [proxy_url, raw_url]:
                if not candidate_url:
                    continue
                try:
                    resp = req_session.get(candidate_url, timeout=30, allow_redirects=True)
                    if resp.status_code == 200 and len(resp.content) > 3000 and (b"%PDF" in resp.content[:10] or "application/pdf" in resp.headers.get("Content-Type", "")):
                        with open(file_path, "wb") as f:
                            f.write(resp.content)
                        success = True
                        break

                    if resp.status_code == 200 and "text/html" in resp.headers.get("Content-Type", ""):
                        if "ieeexplore" in resp.url and "/document/" in resp.url:
                            m_doc = re.search(r'/document/(\d+)', resp.url)
                            if m_doc:
                                stamp_url = f"https://ieeexplore-ieee-org-ssl.proxy.kookmin.ac.kr/stamp/stamp.jsp?tp=&arnumber={m_doc.group(1)}"
                                resp = req_session.get(stamp_url, timeout=30)

                        m_iframe = re.search(r'iframe src="([^"]+)"', resp.text)
                        pdf_link = m_iframe.group(1) if m_iframe else None
                        if not pdf_link:
                            m_href = re.search(r'href="([^"]+\.pdf[^"]*)"', resp.text)
                            if m_href:
                                pdf_link = m_href.group(1)

                        if pdf_link:
                            if not pdf_link.startswith("http"):
                                base = f"{urllib.parse.urlparse(resp.url).scheme}://{urllib.parse.urlparse(resp.url).netloc}"
                                pdf_link = urllib.parse.urljoin(base, pdf_link)
                            
                            req_session.headers.update({"Referer": resp.url})
                            pdf_resp = req_session.get(pdf_link, timeout=60, stream=True)
                            if pdf_resp.status_code == 200 and (b"%PDF" in pdf_resp.content[:10] or len(pdf_resp.content) > 5000):
                                with open(file_path, "wb") as f:
                                    f.write(pdf_resp.content)
                                success = True
                                break
                except Exception:
                    pass

            if success:
                redownloaded_count += 1
                print("[SUCCESS (Real PDF Cached)]", flush=True)
            else:
                failed_count += 1
                if purge_invalid:
                    try:
                        if os.path.exists(file_path):
                            os.remove(file_path)
                            deleted_count += 1
                    except Exception:
                        pass
                    print("[DELETED (Mock/No URL Removed)]", flush=True)
                else:
                    print("[SKIPPED/UNAVAILABLE]", flush=True)

        return {
            "total_mocks_found": total_mocks,
            "processed": min(len(mock_candidates), max_papers) if max_papers > 0 else len(mock_candidates),
            "redownloaded": redownloaded_count,
            "failed": failed_count,
            "deleted": deleted_count,
        }
