import logging
import urllib.parse
import re
from typing import List, Optional
from bs4 import BeautifulSoup
import requests
try:
    from scrapers.base_scraper import BaseScraper
    from database.models import PaperMetadata
except ImportError:
    from .base_scraper import BaseScraper
    from ..database.models import PaperMetadata

class SpringerScraper(BaseScraper):
    def search(self, query: str, category: str, max_results: int = 20) -> List[PaperMetadata]:
        self.logger.info(f"Searching Springer for: {query}")
        self._apply_delay()
        
        search_cfg = self.config.get("search", {})
        date_range = search_cfg.get("date_range", {})
        start_year = date_range.get("start_year", 2015)
        end_year = date_range.get("end_year", 2026)

        encoded_query = urllib.parse.quote(query)
        base_url = "https://link-springer-com-ssl.proxy.kookmin.ac.kr" if self.config.get("use_proxy", True) else "https://link.springer.com"
        search_url = f"{base_url}/search?query={encoded_query}&facet-start-year={start_year}&facet-end-year={end_year}&search-within=Journal"
        
        results = []
        try:
            if not self.session:
                self.session = requests.Session()
                
            response = self.session.get(search_url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, "html.parser")
            articles = soup.find_all("li", class_="c-list-group__item") or soup.find_all("li", class_="has-image")
            
            for article in articles[:max_results]:
                title_elem = article.find("a", class_="title") or article.find("a", class_="c-card__title")
                title = title_elem.text.strip() if title_elem else ""
                base_url = "https://link-springer-com-ssl.proxy.kookmin.ac.kr" if self.config.get("use_proxy", True) else "https://link.springer.com"
                url = base_url + title_elem["href"] if title_elem and "href" in title_elem.attrs else ""
                
                authors_elem = article.find("span", class_="authors") or article.find("span", class_="c-author-list")
                authors = authors_elem.text.strip() if authors_elem else ""
                
                year_elem = article.find("span", class_="year") or article.find("span", class_="c-meta__item")
                year_match = re.search(r'\d{4}', year_elem.text) if year_elem else None
                year = int(year_match.group(0)) if year_match else None
                
                doi = ""
                if url and "/article/" in url:
                    doi = url.split("/article/")[1].split("?")[0]
                
                paper = PaperMetadata(
                    title=title,
                    authors=authors,
                    journal="",
                    year=year if year else 0,
                    doi=doi,
                    abstract="",
                    keywords="",
                    url=url,
                    source_db="springer",
                    category=category,
                    search_query=query,
                    download_status="pending",
                    created_at="",
                )
                results.append(paper)
        except Exception as e:
            self.logger.error(f"Error searching Springer: {e}")
            
        return results

    def get_pdf_url(self, paper: PaperMetadata) -> Optional[str]:
        base_url = "https://link-springer-com-ssl.proxy.kookmin.ac.kr" if self.config.get("use_proxy", True) else "https://link.springer.com"
        if paper.doi:
            return f"{base_url}/content/pdf/{paper.doi}.pdf"
            
        if not paper.url:
            return None
            
        self._apply_delay()
        try:
            if not self.session:
                self.session = requests.Session()
            response = self.session.get(paper.url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, "html.parser")
            pdf_link = soup.find("a", class_="c-pdf-download__link")
            if pdf_link and "href" in pdf_link.attrs:
                base_url = "https://link-springer-com-ssl.proxy.kookmin.ac.kr" if self.config.get("use_proxy", True) else "https://link.springer.com"
                return base_url + pdf_link["href"]
        except Exception as e:
            self.logger.error(f"Error getting PDF URL for Springer: {e}")
            
        return None
