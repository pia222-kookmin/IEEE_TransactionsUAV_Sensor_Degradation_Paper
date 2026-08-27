import re
from typing import List

try:
    from database.db_manager import DatabaseManager
    from database.models import PaperMetadata
except ImportError:
    from ..database.db_manager import DatabaseManager
    from ..database.models import PaperMetadata

class Deduplicator:
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager

    def _normalize_title(self, title: str) -> str:
        if not title:
            return ""
        # Remove special characters and convert to lowercase
        normalized = re.sub(r'[^a-zA-Z0-9]', '', title.lower())
        return normalized

    def is_duplicate(self, paper: PaperMetadata) -> bool:
        if paper.doi and self.db_manager.doi_exists(paper.doi):
            return True
        return False

    def deduplicate_list(self, papers: List[PaperMetadata]) -> List[PaperMetadata]:
        unique_papers = []
        seen_dois = set()
        seen_titles = set()

        for paper in papers:
            # check db
            if paper.doi and self.db_manager.doi_exists(paper.doi):
                continue
                
            # check current list
            if paper.doi:
                if paper.doi in seen_dois:
                    continue
                seen_dois.add(paper.doi)
                
            norm_title = self._normalize_title(paper.title)
            if norm_title in seen_titles:
                continue
            seen_titles.add(norm_title)
            
            unique_papers.append(paper)
            
        return unique_papers
