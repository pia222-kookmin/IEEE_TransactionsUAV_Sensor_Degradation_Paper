"""Relational Memory Database Models for Structured Research Entities (Phase 3.1).

Defines schema for papers, authors, topics, experiments, research_projects,
and research_questions for PostgreSQL / SQLite.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

# Many-to-Many association tables
paper_authors_table = Table(
    "paper_authors",
    Base.metadata,
    Column("paper_id", String(64), ForeignKey("papers.paper_id"), primary_key=True),
    Column("author_id", String(64), ForeignKey("authors.author_id"), primary_key=True),
)

paper_topics_table = Table(
    "paper_topics",
    Base.metadata,
    Column("paper_id", String(64), ForeignKey("papers.paper_id"), primary_key=True),
    Column("topic_id", String(64), ForeignKey("topics.topic_id"), primary_key=True),
)

project_papers_table = Table(
    "project_papers",
    Base.metadata,
    Column("project_id", String(64), ForeignKey("research_projects.project_id"), primary_key=True),
    Column("paper_id", String(64), ForeignKey("papers.paper_id"), primary_key=True),
)


class AuthorModel(Base):
    __tablename__ = "authors"

    author_id = Column(String(64), primary_key=True)
    name = Column(String(255), nullable=False, index=True)
    affiliation = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    h_index = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    papers = relationship("PaperModel", secondary=paper_authors_table, back_populates="authors")


class TopicModel(Base):
    __tablename__ = "topics"

    topic_id = Column(String(64), primary_key=True)
    name = Column(String(128), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    parent_topic_id = Column(String(64), ForeignKey("topics.topic_id"), nullable=True)

    papers = relationship("PaperModel", secondary=paper_topics_table, back_populates="topics")


class PaperModel(Base):
    __tablename__ = "papers"

    paper_id = Column(String(64), primary_key=True)
    title = Column(Text, nullable=False, index=True)
    title_normalized = Column(Text, nullable=False, index=True)
    abstract = Column(Text, nullable=True)
    publication_date = Column(String(32), nullable=True)
    venue = Column(String(255), nullable=True)
    doi = Column(String(128), nullable=True, index=True)
    arxiv_id = Column(String(64), nullable=True, index=True)
    url = Column(Text, nullable=True)
    pdf_url = Column(Text, nullable=True)
    github_url = Column(Text, nullable=True)
    citation_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    authors = relationship("AuthorModel", secondary=paper_authors_table, back_populates="papers")
    topics = relationship("TopicModel", secondary=paper_topics_table, back_populates="papers")
    experiments = relationship("ExperimentModel", back_populates="paper")


class ExperimentModel(Base):
    __tablename__ = "experiments"

    experiment_id = Column(String(64), primary_key=True)
    paper_id = Column(String(64), ForeignKey("papers.paper_id"), nullable=False)
    name = Column(String(255), nullable=False)
    dataset = Column(String(128), nullable=True)
    metric_name = Column(String(64), nullable=True)
    metric_value = Column(Float, nullable=True)
    baseline_value = Column(Float, nullable=True)
    config_json = Column(Text, default="{}")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    paper = relationship("PaperModel", back_populates="experiments")


class ResearchProjectModel(Base):
    __tablename__ = "research_projects"

    project_id = Column(String(64), primary_key=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(32), default="active")  # active, completed, archived
    tags_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    questions = relationship("ResearchQuestionModel", back_populates="project")
    papers = relationship("PaperModel", secondary=project_papers_table)


class ResearchQuestionModel(Base):
    __tablename__ = "research_questions"

    question_id = Column(String(64), primary_key=True)
    project_id = Column(String(64), ForeignKey("research_projects.project_id"), nullable=False)
    question_text = Column(Text, nullable=False)
    hypothesis = Column(Text, nullable=True)
    status = Column(String(32), default="open")  # open, answering, answered, refuted
    conclusion = Column(Text, nullable=True)
    confidence_score = Column(Float, default=0.0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    project = relationship("ResearchProjectModel", back_populates="questions")
