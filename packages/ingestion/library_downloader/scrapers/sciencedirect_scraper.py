import logging
import urllib.parse
from typing import List, Optional
from bs4 import BeautifulSoup
import requests
try:
    from scrapers.base_scraper import BaseScraper
    from database.models import PaperMetadata
except ImportError:
    from .base_scraper import BaseScraper
    from ..database.models import PaperMetadata

class ScienceDirectScraper(BaseScraper):
    def search(self, query: str, category: str, max_results: int = 20) -> List[PaperMetadata]:
        self.logger.info(f"Searching ScienceDirect for: {query}")
        self._apply_delay()
        
        search_cfg = self.config.get("search", {})
        date_range = search_cfg.get("date_range", {})
        start_year = date_range.get("start_year", 2015)
        end_year = date_range.get("end_year", 2026)

        encoded_query = urllib.parse.quote(query)
        base_url = "https://www-sciencedirect-com-ssl.proxy.kookmin.ac.kr" if self.config.get("use_proxy", True) else "https://www.sciencedirect.com"
        search_url = f"{base_url}/search?qs={encoded_query}&date={start_year}-{end_year}&show=25&sortBy=relevance"
        
        results = []
        try:
            if not self.session:
                self.session = requests.Session()
                
            response = self.session.get(search_url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, "html.parser")
            articles = soup.find_all("div", class_="result-item-content")
            
            for article in articles[:max_results]:
                title_elem = article.find("a", class_="result-list-title-link")
                title = title_elem.text.strip() if title_elem else ""
                base_url = "https://www-sciencedirect-com-ssl.proxy.kookmin.ac.kr" if self.config.get("use_proxy", True) else "https://www.sciencedirect.com"
                url = base_url + title_elem["href"] if title_elem and "href" in title_elem.attrs else ""
                
                authors_elem = article.find("ol", class_="Authors")
                authors = authors_elem.text.strip() if authors_elem else ""
                
                paper = PaperMetadata(
                    title=title,
                    authors=authors,
                    journal="",
                    year=0,
                    doi="",
                    abstract="",
                    keywords="",
                    url=url,
                    source_db="sciencedirect",
                    category=category,
                    search_query=query,
                    download_status="pending",
                    created_at="",
                )
                results.append(paper)
        except Exception as e:
            self.logger.error(f"Error searching ScienceDirect: {e}")
            
        return results

    def get_pdf_url(self, paper: PaperMetadata) -> Optional[str]:
        if not paper.url:
            return None
            
        self._apply_delay()
        try:
            if "/pii/" in paper.url:
                pii = paper.url.split("/pii/")[1].split("?")[0].split("#")[0]
                base_url = "https://www-sciencedirect-com-ssl.proxy.kookmin.ac.kr" if self.config.get("use_proxy", True) else "https://www.sciencedirect.com"
                return f"{base_url}/science/article/pii/{pii}/pdfft"
                
            if not self.session:
                self.session = requests.Session()
            response = self.session.get(paper.url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, "html.parser")
            pdf_link = soup.find("a", class_="pdf-download-btn")
            if pdf_link and "href" in pdf_link.attrs:
                base_url = "https://www-sciencedirect-com-ssl.proxy.kookmin.ac.kr" if self.config.get("use_proxy", True) else "https://www.sciencedirect.com"
                return base_url + pdf_link["href"]
                
        except Exception as e:
            self.logger.error(f"Error getting PDF URL for ScienceDirect: {e}")
            
        return None
