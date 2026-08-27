"""Personal Research Tutor Package (Phase 6).

Transforms scientific papers into pedagogical learning packages with 8-stage decomposition,
10 artifact types, and 5 learning levels.
"""

from packages.tutor.models import (
    EquationExplanation,
    ImportantConcept,
    LearningLevel,
    LearningMaterial,
    PracticeExercise,
    QuizItem,
)
from packages.tutor.generator import LearningMaterialGenerator

__all__ = [
    "LearningLevel",
    "LearningMaterial",
    "QuizItem",
    "EquationExplanation",
    "ImportantConcept",
    "PracticeExercise",
    "LearningMaterialGenerator",
]
