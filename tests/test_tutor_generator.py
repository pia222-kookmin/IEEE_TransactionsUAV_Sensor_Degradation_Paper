"""Tests for Personal Research Tutor & Learning Material Generator (Phase 6)."""

import pytest
from packages.tutor.generator import LearningMaterialGenerator
from packages.tutor.models import (
    EquationExplanation,
    ImportantConcept,
    LearningLevel,
    LearningMaterial,
    PracticeExercise,
    QuizItem,
)


def test_tutor_models_and_level_hierarchy():
    """Verifies LearningMaterial schema, quiz items, and equation explanations."""
    concept = ImportantConcept(
        name="Stateful Authorization",
        definition="Continuous revalidation of permissions",
        analogy="Passport control at each border",
    )
    equation = EquationExplanation(
        equation_name="State Invariant",
        latex_formula="P(E=1 | Valid(R,S))=1",
        variable_glossary={"R": "Request", "S": "State"},
        intuitive_explanation="Guarantees exact-once effect",
    )
    quiz = QuizItem(
        question_id="q1",
        question="What prevents duplicate effects?",
        options=["A. Delivery Fence", "B. Dropping Packets", "C. Restarting DB"],
        correct_option_index=0,
        explanation="Delivery fence guarantees single successor",
        concept_tested="Delivery Fence",
    )
    practice = PracticeExercise(
        title="Implement Fence",
        objective="Write an idempotent gate",
        step_by_step_tasks=["Task 1", "Task 2"],
        expected_output_or_outcome="Zero duplicates",
    )

    mat = LearningMaterial(
        paper_id="pap_test_001",
        title="Test Paper",
        level=LearningLevel.LEVEL_1,
        created_at="2026-08-25T00:00:00Z",
        summary="Test summary",
        beginner_explanation="Beginner metaphor",
        technical_explanation="Technical depth",
        important_concepts=[concept],
        core_equations=[equation],
        architecture_description="Layered arch",
        implementation_guide="Roadmap",
        python_example_code="print('hello')",
        practice_exercises=[practice],
        quizzes=[quiz],
        review_questions=["Question 1"],
    )

    assert mat.paper_id == "pap_test_001"
    assert mat.level == LearningLevel.LEVEL_1
    assert len(mat.important_concepts) == 1
    assert len(mat.core_equations) == 1
    assert len(mat.quizzes) == 1


def test_learning_material_generator_levels():
    """Verifies level 1 (beginner) and level 3 (code implementation) generation."""
    generator = LearningMaterialGenerator()
    try:
        paper_id = "pap_01a0327a0478_61bd16ce18a5"
        
        # Test Level 1: Beginner Concept Mastery
        mat_lvl1 = generator.generate_material(paper_id=paper_id, level=1)
        assert mat_lvl1.level == LearningLevel.LEVEL_1
        assert len(mat_lvl1.summary) > 0
        assert len(mat_lvl1.beginner_explanation) > 0
        assert len(mat_lvl1.quizzes) >= 1
        
        rendered_md = generator.render_markdown_report(mat_lvl1)
        assert "# Personal Research Tutor:" in rendered_md
        assert "## [1] 3-Sentence Executive Summary" in rendered_md
        assert "## [10] Concept Check Quiz" in rendered_md

        # Test Level 3: Code Implementation Mastery
        mat_lvl3 = generator.generate_material(paper_id=paper_id, level=3)
        assert mat_lvl3.level == LearningLevel.LEVEL_3
        assert len(mat_lvl3.python_example_code) > 0
        assert len(mat_lvl3.practice_exercises) >= 1
    finally:
        generator.close()
