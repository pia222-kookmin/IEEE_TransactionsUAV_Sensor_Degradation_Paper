import sqlite3
import os
import pandas as pd
from typing import List, Optional, Dict

try:
    from database.models import PaperMetadata
except ImportError:
    from .models import PaperMetadata

class DatabaseManager:
    def __init__(self, db_path: str):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_db()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS papers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    authors TEXT,
                    journal TEXT,
                    year INTEGER,
                    doi TEXT UNIQUE,
                    abstract TEXT,
                    keywords TEXT,
                    url TEXT,
                    pdf_url TEXT,
                    source_db TEXT,
                    category TEXT,
                    search_query TEXT,
                    download_status TEXT,
                    local_path TEXT,
                    created_at TEXT
                )
            ''')
            conn.commit()

    def insert_paper(self, paper: PaperMetadata) -> int:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO papers (
                    title, authors, journal, year, doi, abstract, keywords,
                    url, pdf_url, source_db, category, search_query,
                    download_status, local_path, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                paper.title, paper.authors, paper.journal, paper.year, paper.doi,
                paper.abstract, paper.keywords, paper.url, paper.pdf_url,
                paper.source_db, paper.category, paper.search_query,
                paper.download_status, paper.local_path, paper.created_at
            ))
            conn.commit()
            return cursor.lastrowid

    def update_paper(self, paper: PaperMetadata):
        if not paper.id and not paper.doi:
            raise ValueError("Must have id or doi to update")
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if paper.id:
                cursor.execute('''
                    UPDATE papers SET
                        title=?, authors=?, journal=?, year=?, doi=?, abstract=?, keywords=?,
                        url=?, pdf_url=?, source_db=?, category=?, search_query=?,
                        download_status=?, local_path=?, created_at=?
                    WHERE id=?
                ''', (
                    paper.title, paper.authors, paper.journal, paper.year, paper.doi,
                    paper.abstract, paper.keywords, paper.url, paper.pdf_url,
                    paper.source_db, paper.category, paper.search_query,
                    paper.download_status, paper.local_path, paper.created_at,
                    paper.id
                ))
            else:
                cursor.execute('''
                    UPDATE papers SET
                        title=?, authors=?, journal=?, year=?, abstract=?, keywords=?,
                        url=?, pdf_url=?, source_db=?, category=?, search_query=?,
                        download_status=?, local_path=?, created_at=?
                    WHERE doi=?
                ''', (
                    paper.title, paper.authors, paper.journal, paper.year,
                    paper.abstract, paper.keywords, paper.url, paper.pdf_url,
                    paper.source_db, paper.category, paper.search_query,
                    paper.download_status, paper.local_path, paper.created_at,
                    paper.doi
                ))
            conn.commit()

    def _row_to_paper(self, row) -> PaperMetadata:
        return PaperMetadata(
            id=row[0], title=row[1], authors=row[2], journal=row[3], year=row[4],
            doi=row[5], abstract=row[6], keywords=row[7], url=row[8], pdf_url=row[9],
            source_db=row[10], category=row[11], search_query=row[12],
            download_status=row[13], local_path=row[14], created_at=row[15]
        )

    def get_paper_by_doi(self, doi: str) -> Optional[PaperMetadata]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM papers WHERE doi = ?', (doi,))
            row = cursor.fetchone()
            if row:
                return self._row_to_paper(row)
            return None

    def get_papers_by_category(self, category: str) -> List[PaperMetadata]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM papers WHERE category = ?', (category,))
            rows = cursor.fetchall()
            return [self._row_to_paper(row) for row in rows]

    def get_all_papers(self) -> List[PaperMetadata]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM papers')
            rows = cursor.fetchall()
            return [self._row_to_paper(row) for row in rows]

    def get_pending_papers(self) -> List[PaperMetadata]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM papers WHERE download_status IS NULL OR download_status != 'SUCCESS'")
            rows = cursor.fetchall()
            return [self._row_to_paper(row) for row in rows]

    def get_pending_papers_by_category(self, category: str) -> List[PaperMetadata]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM papers WHERE (download_status IS NULL OR download_status != 'SUCCESS') AND category = ?", (category,))
            rows = cursor.fetchall()
            return [self._row_to_paper(row) for row in rows]

    def doi_exists(self, doi: str) -> bool:
        if not doi:
            return False
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT 1 FROM papers WHERE doi = ?', (doi,))
            return cursor.fetchone() is not None

    def get_stats(self) -> Dict[str, Dict[str, int]]:
        stats = {}
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT category, download_status, COUNT(*) FROM papers GROUP BY category, download_status')
            rows = cursor.fetchall()
            for category, status, count in rows:
                if category not in stats:
                    stats[category] = {}
                stats[category][status] = count
        return stats

    def export_to_csv(self, csv_path: str):
        papers = self.get_all_papers()
        df = pd.DataFrame([p.to_csv_row() for p in papers])
        os.makedirs(os.path.dirname(os.path.abspath(csv_path)), exist_ok=True)
        df.to_csv(csv_path, index=False, encoding='utf-8-sig')
