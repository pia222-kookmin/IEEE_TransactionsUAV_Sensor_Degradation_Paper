"""Data Models for Personal Research Tutor and Learning Material Generator (Phase 6)."""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class LearningLevel(int, Enum):
    """5-Tier Learning Mastery Levels."""
    LEVEL_1 = 1  # 개념 이해 (Intuitive & Beginner)
    LEVEL_2 = 2  # 논문 이해 (Structural & Deep Academic)
    LEVEL_3 = 3  # 코드 구현 (Python/PyTorch Implementation)
    LEVEL_4 = 4  # 실험 재현 (Experimental Reproduction & Benchmark)
    LEVEL_5 = 5  # 연구 변형 (Research Mutation & Future Directions)


class ImportantConcept(BaseModel):
    """Key concept with glossary definition and intuitive analogy."""
    name: str
    definition: str
    analogy: Optional[str] = None
    why_it_matters: Optional[str] = None


class EquationExplanation(BaseModel):
    """Formal mathematical equation with detailed variable mapping."""
    equation_name: str
    latex_formula: str
    variable_glossary: Dict[str, str] = Field(default_factory=dict)
    intuitive_explanation: str
    execution_step: Optional[str] = None


class QuizItem(BaseModel):
    """Self-assessment multiple-choice or short-answer question."""
    question_id: str
    question: str
    options: List[str] = Field(default_factory=list)
    correct_option_index: int = 0
    explanation: str
    concept_tested: str


class PracticeExercise(BaseModel):
    """Hands-on coding or conceptual practice assignment."""
    title: str
    objective: str
    starter_code: Optional[str] = None
    step_by_step_tasks: List[str] = Field(default_factory=list)
    expected_output_or_outcome: str


class LearningMaterial(BaseModel):
    """Comprehensive 10-Artifact Learning Package for a target paper."""
    paper_id: str
    title: str
    level: LearningLevel = LearningLevel.LEVEL_2
    created_at: str

    # 1. 논문 요약
    summary: str

    # 2. 입문자 직관적 설명
    beginner_explanation: str

    # 3. 기술적 심층 설명
    technical_explanation: str

    # 4. 핵심 개념 및 용어 설명 (Glossary)
    important_concepts: List[ImportantConcept] = Field(default_factory=list)

    # 5. 핵심 수식 해설
    core_equations: List[EquationExplanation] = Field(default_factory=list)

    # 6. Architecture 설명
    architecture_description: str
    architecture_components: List[Dict[str, str]] = Field(default_factory=list)

    # 7. 구현 방법 및 로드맵
    implementation_guide: str

    # 8. Python 예제 코드
    python_example_code: str

    # 9. 실습 과제
    practice_exercises: List[PracticeExercise] = Field(default_factory=list)

    # 10. 자가진단 Quiz & 심층 고찰 질문
    quizzes: List[QuizItem] = Field(default_factory=list)
    review_questions: List[str] = Field(default_factory=list)

    # Level 5 연구 변형 및 확장 아이디어
    research_applications: List[str] = Field(default_factory=list)
