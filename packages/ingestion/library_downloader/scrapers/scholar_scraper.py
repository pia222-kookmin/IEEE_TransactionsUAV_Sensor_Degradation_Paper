import logging
import random
import time
from typing import List, Optional
try:
    from scholarly import scholarly
    SCHOLARLY_AVAILABLE = True
except ImportError:
    scholarly = None
    SCHOLARLY_AVAILABLE = False
try:
    from scrapers.base_scraper import BaseScraper
    from database.models import PaperMetadata
except ImportError:
    from .base_scraper import BaseScraper
    from ..database.models import PaperMetadata

class ScholarScraper(BaseScraper):
    def search(self, query: str, category: str, max_results: int = 20) -> List[PaperMetadata]:
        if not SCHOLARLY_AVAILABLE:
            self.logger.warning("scholarly 패키지가 설치되어 있지 않아 Google Scholar 검색을 건너뜁니다.")
            return []
            
        self.logger.info(f"Searching Google Scholar for: {query}")
        
        # Add random delay to avoid blocking
        delay = random.uniform(5.0, 10.0)
        time.sleep(delay)
        
        results = []
        try:
            search_query = scholarly.search_pubs(query)
            
            for _ in range(max_results):
                try:
                    pub = next(search_query)
                    
                    title = pub.get("bib", {}).get("title", "")
                    authors = ", ".join(pub.get("bib", {}).get("author", []))
                    year_str = pub.get("bib", {}).get("pub_year", "")
                    year = int(year_str) if year_str.isdigit() else None
                    abstract = pub.get("bib", {}).get("abstract", "")
                    url = pub.get("pub_url", "")
                    
                    doi = "" # Scholar doesn't typically provide DOI directly without extra requests
                    
                    paper = PaperMetadata(
                        title=title,
                        authors=authors,
                        journal=pub.get("bib", {}).get("venue", ""),
                        year=year if year else 0,
                        doi=doi,
                        abstract=abstract,
                        keywords="",
                        url=url,
                        pdf_url=pub.get("eprint_url", ""),
                        source_db="scholar",
                        category=category,
                        search_query=query,
                        download_status="pending",
                        created_at="",
                    )
                    results.append(paper)
                except StopIteration:
                    break
        except Exception as e:
            self.logger.error(f"Error searching Google Scholar: {e}")
            
        return results

    def get_pdf_url(self, paper: PaperMetadata) -> Optional[str]:
        # Return eprint_url if we stored it in pdf_url during search
        return paper.pdf_url if paper.pdf_url else None
