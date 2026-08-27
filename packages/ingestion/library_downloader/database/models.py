from dataclasses import dataclass
from typing import Optional
import json

@dataclass
class PaperMetadata:
    title: str
    authors: str
    journal: str
    year: int
    doi: str
    abstract: str
    keywords: str
    url: str
    source_db: str
    category: str
    search_query: str
    download_status: str
    created_at: str
    id: Optional[int] = None
    pdf_url: Optional[str] = None
    local_path: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "authors": self.authors,
            "journal": self.journal,
            "year": self.year,
            "doi": self.doi,
            "abstract": self.abstract,
            "keywords": self.keywords,
            "url": self.url,
            "pdf_url": self.pdf_url,
            "source_db": self.source_db,
            "category": self.category,
            "search_query": self.search_query,
            "download_status": self.download_status,
            "local_path": self.local_path,
            "created_at": self.created_at
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'PaperMetadata':
        return cls(**data)

    def to_csv_row(self) -> dict:
        return self.to_dict()
