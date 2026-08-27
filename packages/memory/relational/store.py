"""Relational Memory Store implementation supporting PostgreSQL and SQLite (Phase 3.1)."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import scoped_session, sessionmaker

from packages.memory.relational.models import (
    AuthorModel,
    Base,
    ExperimentModel,
    PaperModel,
    ResearchProjectModel,
    ResearchQuestionModel,
    TopicModel,
    project_papers_table,
)


class RelationalMemoryStore:
    """Manages relational entities with seamless SQLite / PostgreSQL engine support."""

    def __init__(self, db_url: Optional[str] = None):
        # Priority: explicit arg -> POSTGRES_URL -> local SQLite fallback
        self.db_url = db_url or os.getenv("POSTGRES_URL") or os.getenv("DATABASE_URL", "sqlite:///data/research_harness.db")
        if self.db_url.startswith("sqlite"):
            self.engine = create_engine(self.db_url, connect_args={"check_same_thread": False})
        else:
            self.engine = create_engine(self.db_url, pool_size=10, max_overflow=20)

        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(bind=self.engine)
        self.Session = scoped_session(self.session_factory)

    def close(self) -> None:
        """Disposes the underlying engine."""
        if hasattr(self, "engine") and self.engine:
            self.engine.dispose()

    def save_paper(self, paper_dict: Dict[str, Any]) -> PaperModel:
        """Helper alias to sync paper from dictionary payload."""
        return self.sync_paper(
            paper_id=paper_dict.get("paper_id", ""),
            title=paper_dict.get("title", ""),
            abstract=paper_dict.get("abstract"),
            publication_date=paper_dict.get("publication_date"),
            venue=paper_dict.get("venue"),
            doi=paper_dict.get("doi"),
            arxiv_id=paper_dict.get("arxiv_id"),
            url=paper_dict.get("url"),
            pdf_url=paper_dict.get("pdf_url"),
            github_url=paper_dict.get("github_url"),
            citation_count=paper_dict.get("citation_count", 0),
            author_names=paper_dict.get("author_names"),
            topic_names=paper_dict.get("topic_names"),
        )

    def sync_paper(
        self,
        paper_id: str,
        title: str,


        abstract: Optional[str] = None,
        publication_date: Optional[str] = None,
        venue: Optional[str] = None,
        doi: Optional[str] = None,
        arxiv_id: Optional[str] = None,
        url: Optional[str] = None,
        pdf_url: Optional[str] = None,
        github_url: Optional[str] = None,
        citation_count: int = 0,
        author_names: Optional[List[str]] = None,
        topic_names: Optional[List[str]] = None,
    ) -> PaperModel:
        with self.Session() as session:
            paper = session.query(PaperModel).filter_by(paper_id=paper_id).first()
            if not paper:
                paper = PaperModel(
                    paper_id=paper_id,
                    title=title,
                    title_normalized=title.lower().strip(),
                    abstract=abstract,
                    publication_date=publication_date,
                    venue=venue,
                    doi=doi,
                    arxiv_id=arxiv_id,
                    url=url,
                    pdf_url=pdf_url,
                    github_url=github_url,
                    citation_count=citation_count,
                )
                session.add(paper)
            else:
                paper.title = title
                paper.abstract = abstract or paper.abstract
                paper.venue = venue or paper.venue
                paper.doi = doi or paper.doi
                paper.arxiv_id = arxiv_id or paper.arxiv_id
                paper.pdf_url = pdf_url or paper.pdf_url
                paper.github_url = github_url or paper.github_url
                paper.citation_count = citation_count or paper.citation_count

            # Link Authors
            if author_names:
                for name in author_names:
                    name_clean = name.strip()
                    if not name_clean:
                        continue
                    author = session.query(AuthorModel).filter_by(name=name_clean).first()
                    if not author:
                        import uuid
                        author = AuthorModel(author_id=f"auth_{uuid.uuid4().hex[:12]}", name=name_clean)
                        session.add(author)
                    if author not in paper.authors:
                        paper.authors.append(author)

            # Link Topics
            if topic_names:
                for tname in topic_names:
                    tname_clean = tname.strip()
                    if not tname_clean:
                        continue
                    topic = session.query(TopicModel).filter_by(name=tname_clean).first()
                    if not topic:
                        import uuid
                        topic = TopicModel(topic_id=f"top_{uuid.uuid4().hex[:12]}", name=tname_clean)
                        session.add(topic)
                    if topic not in paper.topics:
                        paper.topics.append(topic)

            session.commit()
            return paper

    def get_paper(self, paper_id: str) -> Optional[Dict[str, Any]]:
        with self.Session() as session:
            paper = session.query(PaperModel).filter_by(paper_id=paper_id).first()
            if not paper:
                # Substring fallback
                paper = session.query(PaperModel).filter(PaperModel.paper_id.like(f"%{paper_id}%")).first()
            if paper:
                return {
                    "paper_id": paper.paper_id,
                    "title": paper.title,
                    "abstract": paper.abstract,
                    "venue": paper.venue,
                    "doi": paper.doi,
                    "arxiv_id": paper.arxiv_id,
                    "citation_count": paper.citation_count,
                    "authors": [a.name for a in paper.authors],
                    "topics": [t.name for t in paper.topics],
                }
            return None

    def get_all_papers(self, limit: int = 200) -> List[Dict[str, Any]]:
        with self.Session() as session:
            papers = session.query(PaperModel).limit(limit).all()
            return [
                {
                    "paper_id": p.paper_id,
                    "title": p.title,
                    "abstract": p.abstract,
                    "venue": p.venue,
                    "doi": p.doi,
                    "arxiv_id": p.arxiv_id,
                    "citation_count": p.citation_count,
                    "authors": [a.name for a in p.authors],
                }
                for p in papers
            ]

    # --- Project & Research Questions ---
    def create_project(self, project_id: str, title: str, description: Optional[str] = None, tags: Optional[List[str]] = None) -> None:
        with self.Session() as session:
            proj = ResearchProjectModel(
                project_id=project_id,
                title=title,
                description=description,
                tags_json=json.dumps(tags or [], default=str),
            )
            session.merge(proj)
            session.commit()

    def add_question_to_project(
        self,
        question_id: str,
        project_id: str,
        question_text: str,
        hypothesis: Optional[str] = None,
    ) -> None:
        with self.Session() as session:
            q = ResearchQuestionModel(
                question_id=question_id,
                project_id=project_id,
                question_text=question_text,
                hypothesis=hypothesis,
            )
            session.merge(q)
            session.commit()

    def link_paper_to_project(self, project_id: str, paper_id: str) -> None:
        with self.Session() as session:
            proj = session.query(ResearchProjectModel).filter_by(project_id=project_id).first()
            paper = session.query(PaperModel).filter_by(paper_id=paper_id).first()
            if proj and paper and paper not in proj.papers:
                proj.papers.append(paper)
                session.commit()

    def get_project_summary(self, project_id: str) -> Optional[Dict[str, Any]]:
        with self.Session() as session:
            proj = session.query(ResearchProjectModel).filter_by(project_id=project_id).first()
            if proj:
                return {
                    "project_id": proj.project_id,
                    "title": proj.title,
                    "description": proj.description,
                    "status": proj.status,
                    "tags": json.loads(proj.tags_json),
                    "questions": [
                        {
                            "question_id": q.question_id,
                            "question": q.question_text,
                            "hypothesis": q.hypothesis,
                            "status": q.status,
                        }
                        for q in proj.questions
                    ],
                    "paper_ids": [p.paper_id for p in proj.papers],
                }
            return None
