import logging
import urllib.parse
import re
from typing import List, Optional
import requests
try:
    from scrapers.base_scraper import BaseScraper
    from database.models import PaperMetadata
except ImportError:
    from .base_scraper import BaseScraper
    from ..database.models import PaperMetadata

class IEEEScraper(BaseScraper):
    def __init__(self, config: dict, session=None):
        super().__init__(config, session)
        self.api_key = self.config.get("api_keys", {}).get("ieee_api_key", "")
        if not self.session:
            self.session = requests.Session()
            
    def search(self, query: str, category: str, max_results: int = 20) -> List[PaperMetadata]:
        self.logger.info(f"Searching IEEE Xplore for: {query}")
        self._apply_delay()
        
        search_cfg = self.config.get("search", {})
        date_range = search_cfg.get("date_range", {})
        start_year = date_range.get("start_year")
        end_year = date_range.get("end_year")

        endpoint = "https://ieeexploreapi.ieee.org/api/v1/search/articles"
        params = {
            "querytext": query,
            "max_records": max_results,
            "start_record": 1,
            "sort_order": "relevance",
            "apikey": self.api_key
        }
        if start_year:
            params["start_year"] = start_year
        if end_year:
            params["end_year"] = end_year
        
        results = []
        try:
            response = self.session.get(endpoint, params=params)
            response.raise_for_status()
            data = response.json()
            
            articles = data.get("articles", [])
            for article in articles:
                authors = []
                if "authors" in article and "authors" in article["authors"]:
                    authors = [author.get("full_name", "") for author in article["authors"]["authors"]]
                
                article_number = article.get("article_number")
                if not article_number and article.get("html_url"):
                    match = re.search(r'arnumber=(\d+)', article.get("html_url")) or re.search(r'document/(\d+)', article.get("html_url"))
                    if match:
                        article_number = match.group(1)
                
                base_url = "https://ieeexplore-ieee-org-ssl.proxy.kookmin.ac.kr" if self.config.get("use_proxy", True) else "https://ieeexplore.ieee.org"
                pdf_url = f"{base_url}/stamp/stamp.jsp?arnumber={article_number}" if article_number else ""

                volume = article.get("volume", "")
                issue = article.get("issue", "")
                start_page = article.get("start_page", "")
                end_page = article.get("end_page", "")
                publication_date = article.get("publication_date", "")
                
                # Check if Early Access (missing volume or pages, or explicit flag)
                is_early_access = not volume or not start_page or "Early Access" in str(article.get("content_type", ""))
                
                if search_cfg.get("exclude_early_access", False) and is_early_access:
                    self.logger.info(f"Skipping Early Access article (unpaginated): {article.get('title', '')}")
                    continue

                paper = PaperMetadata(
                    title=article.get("title", ""),
                    authors=", ".join(authors),
                    journal=article.get("publication_title", ""),
                    year=int(article.get("publication_year", 0)) if article.get("publication_year") else 0,
                    doi=article.get("doi", ""),
                    abstract=article.get("abstract", ""),
                    keywords="",
                    url=article.get("html_url", ""),
                    pdf_url=pdf_url,
                    source_db="ieee",
                    category=category,
                    search_query=query,
                    download_status="pending",
                    created_at="",
                )
                results.append(paper)
        except Exception as e:
            self.logger.error(f"Error searching IEEE Xplore: {e}")
            
        return results

    def get_pdf_url(self, paper: PaperMetadata) -> Optional[str]:
        if not paper.url and not paper.doi:
            return None
            
        article_number = None
        if paper.url:
            match = re.search(r'arnumber=(\d+)', paper.url)
            if match:
                article_number = match.group(1)
                
        if article_number:
            base_url = "https://ieeexplore-ieee-org-ssl.proxy.kookmin.ac.kr" if self.config.get("use_proxy", True) else "https://ieeexplore.ieee.org"
            return f"{base_url}/stamp/stamp.jsp?arnumber={article_number}"
        return None
