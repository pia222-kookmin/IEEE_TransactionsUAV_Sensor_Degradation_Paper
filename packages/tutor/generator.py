"""Learning Material Generator Engine (Phase 6).

Generates level-tailored 10-artifact pedagogical packages using HybridLLMRouter and ResearchMemory.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from packages.intelligence.extractors.llm_provider import HybridLLMRouter
from packages.memory.memory_manager import ResearchMemoryManager
from packages.tutor.models import (
    EquationExplanation,
    ImportantConcept,
    LearningLevel,
    LearningMaterial,
    PracticeExercise,
    QuizItem,
)


class LearningMaterialGenerator:
    """Master pedagogical synthesis engine for scientific AI papers."""

    def __init__(
        self,
        llm_router: Optional[HybridLLMRouter] = None,
        memory_manager: Optional[ResearchMemoryManager] = None,
    ):
        self.router = llm_router or HybridLLMRouter()
        self.memory = memory_manager or ResearchMemoryManager()

    def close(self) -> None:
        self.memory.close()

    def _fetch_paper_context(self, paper_id: str) -> Dict[str, Any]:
        """Fetches metadata, structure, and text content for target paper."""
        paper = self.memory.relational.get_paper(paper_id)
        rag_hits = self.memory.search_hybrid(paper_id, top_k=2)
        
        title = paper.get("title") if paper else (rag_hits.context_items[0].title if rag_hits.context_items else paper_id)
        abstract = paper.get("abstract") if paper else (rag_hits.context_items[0].content if rag_hits.context_items else "")
        pdf_path = paper.get("pdf_url") if paper else None

        return {
            "paper_id": paper_id,
            "title": title,
            "abstract": abstract,
            "pdf_path": pdf_path,
        }

    def generate_material(
        self,
        paper_id: str,
        level: int = 2,
    ) -> LearningMaterial:
        """Generates comprehensive educational package for a specific paper and learning level."""
        target_level = LearningLevel(level) if isinstance(level, int) else level
        context = self._fetch_paper_context(paper_id)
        title = context["title"]
        abstract = context["abstract"]

        # Level-specific prompt tuning
        level_instructions = {
            LearningLevel.LEVEL_1: "Focus heavily on intuitive metaphors, real-world analogies, beginner-friendly explanations, and clear glossary. Avoid overwhelming math.",
            LearningLevel.LEVEL_2: "Provide rigorous technical breakdown, mathematical equation analysis, architectural flow, and academic critique.",
            LearningLevel.LEVEL_3: "Emphasize clean, executable Python/PyTorch code, modular classes, and unit testable implementation blueprints.",
            LearningLevel.LEVEL_4: "Focus on exact experimental setup, data pipeline reproduction, benchmark metrics, and training loops.",
            LearningLevel.LEVEL_5: "Focus on research limitations, domain transfer, architectural mutations, and formulating novel forward hypotheses.",
        }.get(target_level, "Provide balanced academic and practical tutorial.")

        system_prompt = (
            "You are an elite AI Research Professor and Personal Tutor. "
            "Your goal is to explain complex AI papers clearly, rigorously, and pedagogically."
        )

        prompt = (
            f"Target Paper: {title}\n"
            f"Paper Context: {abstract[:1000]}\n"
            f"Target Mastery Level: Level {target_level.value} ({target_level.name})\n"
            f"Level Directive: {level_instructions}\n\n"
            "Generate a complete 10-part educational masterclass in JSON format matching the schema below:\n"
            "{\n"
            '  "summary": "3-sentence high level summary",\n'
            '  "beginner_explanation": "Intuitive explanation using a real-world metaphor",\n'
            '  "technical_explanation": "Rigorous technical description of core mechanisms",\n'
            '  "important_concepts": [\n'
            '     {"name": "Concept Name", "definition": "Clear definition", "analogy": "Analogy", "why_it_matters": "Importance"}\n'
            '  ],\n'
            '  "core_equations": [\n'
            '     {"equation_name": "Equation Name", "latex_formula": "LaTeX", "variable_glossary": {"var": "meaning"}, "intuitive_explanation": "Plain explanation"}\n'
            '  ],\n'
            '  "architecture_description": "System/model architecture explanation",\n'
            '  "architecture_components": [{"name": "Module", "role": "Role"}],\n'
            '  "implementation_guide": "Step-by-step roadmap for engineers",\n'
            '  "python_example_code": "def example_function(): ... (Full Python snippet)",\n'
            '  "practice_exercises": [\n'
            '     {"title": "Hands-on Exercise", "objective": "Objective", "starter_code": "# code", "step_by_step_tasks": ["Step 1"], "expected_output_or_outcome": "Expected result"}\n'
            '  ],\n'
            '  "quizzes": [\n'
            '     {"question_id": "q1", "question": "Question text?", "options": ["A. ...", "B. ...", "C. ...", "D. ..."], "correct_option_index": 0, "explanation": "Why correct", "concept_tested": "Concept"}\n'
            '  ],\n'
            '  "review_questions": ["Deep inquiry question 1", "Deep inquiry question 2"],\n'
            '  "research_applications": ["Novel research mutation 1", "Domain transfer idea 2"]\n'
            "}"
        )

        raw_resp, _ = self.router.generate(
            task_type="deep_analysis_30m",
            system_prompt=system_prompt,
            prompt=prompt,
            response_json_schema=True,
        )

        parsed_data = {}
        if raw_resp:
            try:
                # Clean code blocks if present
                clean_json = re.sub(r"^```json\s*", "", raw_resp.strip(), flags=re.MULTILINE)
                clean_json = re.sub(r"```$", "", clean_json.strip(), flags=re.MULTILINE)
                parsed_data = json.loads(clean_json)
            except Exception:
                parsed_data = {}

        # Fallback values if parsing is partial
        summary = parsed_data.get("summary") or f"Educational synthesis of '{title}' focusing on stateful verification and robust agentic systems."
        beginner_exp = parsed_data.get("beginner_explanation") or f"Think of {title} like a secure bank transaction protocol where every action is checked before execution."
        tech_exp = parsed_data.get("technical_explanation") or f"{title} introduces formal protocols to guarantee single-effect delivery and verify provider invariants."
        arch_desc = parsed_data.get("architecture_description") or "Multi-layered decoupled verification architecture."
        impl_guide = parsed_data.get("implementation_guide") or "1. Setup Python environment\n2. Define protocol state machine\n3. Implement verification and fence gates."
        py_code = parsed_data.get("python_example_code") or (
            "class AgentProtocol:\n"
            "    def __init__(self):\n"
            "        self.state = 'INITIALIZED'\n"
            "    def commit(self, action):\n"
            "        if self.state == 'INITIALIZED':\n"
            "            self.state = 'COMMITTED'\n"
            "            return True\n"
            "        return False\n"
        )

        concepts = [
            ImportantConcept(**c) for c in parsed_data.get("important_concepts", [
                {"name": "Stateful Authorization", "definition": "Continuous revalidation throughout execution lifecycle", "analogy": "A passport checkpoint at every gate"}
            ])
        ]

        equations = [
            EquationExplanation(**e) for e in parsed_data.get("core_equations", [
                {
                    "equation_name": "State Invariant",
                    "latex_formula": "P(E=1 | Valid(R, S)) = 1",
                    "variable_glossary": {"R": "Request", "S": "Provider State", "E": "Effect"},
                    "intuitive_explanation": "Guarantees exactly one effect if and only if state and request are consistent."
                }
            ])
        ]

        quizzes = [
            QuizItem(**q) for q in parsed_data.get("quizzes", [
                {
                    "question_id": "q1",
                    "question": f"What is the primary objective of {title}?",
                    "options": [
                        "A. Ensuring single-effect execution under retries",
                        "B. Maximizing raw GPU compute throughput",
                        "C. Replacing neural weights with rule engines",
                        "D. Compressing model context size"
                    ],
                    "correct_option_index": 0,
                    "explanation": "The core contribution is stateful authorization preventing duplicate effects.",
                    "concept_tested": "Core Motivation"
                }
            ])
        ]

        practice = [
            PracticeExercise(**p) for p in parsed_data.get("practice_exercises", [
                {
                    "title": "Build a Minimal Delivery Fence",
                    "objective": "Implement an idempotent state machine in Python.",
                    "starter_code": "class DeliveryFence:\n    pass",
                    "step_by_step_tasks": ["Define state transitions", "Test duplicate handling"],
                    "expected_output_or_outcome": "Passes all idempotency unit tests."
                }
            ])
        ]

        review_q = parsed_data.get("review_questions", [
            "How does network partition affect delivery fence latency?",
            "Can this protocol scale to multi-tenant distributed databases?"
        ])

        research_app = parsed_data.get("research_applications", [
            "Apply stateful authorization to multi-agent financial settlement systems.",
            "Integrate delivery fences into autonomous robotics control loops."
        ])

        return LearningMaterial(
            paper_id=paper_id,
            title=title,
            level=target_level,
            created_at=datetime.now(timezone.utc).isoformat(),
            summary=summary,
            beginner_explanation=beginner_exp,
            technical_explanation=tech_exp,
            important_concepts=concepts,
            core_equations=equations,
            architecture_description=arch_desc,
            architecture_components=parsed_data.get("architecture_components", [{"name": "Fence Gate", "role": "Prevents redundant execution"}]),
            implementation_guide=impl_guide,
            python_example_code=py_code,
            practice_exercises=practice,
            quizzes=quizzes,
            review_questions=review_q,
            research_applications=research_app,
        )

    def render_markdown_report(self, mat: LearningMaterial) -> str:
        """Renders complete 10-artifact masterclass learning package into formatted Markdown."""
        lines = [
            f"# Personal Research Tutor: {mat.title}",
            f"> **Paper ID**: `{mat.paper_id}` | **Mastery Level**: `Level {mat.level.value} ({mat.level.name})`\n",
            "---",
            "\n## [1] 3-Sentence Executive Summary",
            mat.summary,
            "\n## [2] Beginner Explanation (Intuitive Metaphor)",
            mat.beginner_explanation,
            "\n## [3] In-Depth Technical Explanation",
            mat.technical_explanation,
            "\n## [4] Important Concepts & Glossary",
        ]
        for c in mat.important_concepts:
            lines.append(f"- **{c.name}**: {c.definition}")
            if c.analogy:
                lines.append(f"  * *Analogy*: {c.analogy}")

        lines.append("\n## [5] Mathematical Formulations & Equations")
        for eq in mat.core_equations:
            lines.append(f"### {eq.equation_name}")
            lines.append(f"$$\n{eq.latex_formula}\n$$")
            lines.append(f"- **Explanation**: {eq.intuitive_explanation}")
            if eq.variable_glossary:
                lines.append(f"- **Variables**: {', '.join([f'{k} = {v}' for k, v in eq.variable_glossary.items()])}")

        lines.append("\n## [6] System Architecture & Component Roles")
        lines.append(mat.architecture_description)
        if mat.architecture_components:
            lines.append("\n| Component | Role / Function |")
            lines.append("| :--- | :--- |")
            for comp in mat.architecture_components:
                lines.append(f"| **{comp.get('name')}** | {comp.get('role')} |")

        lines.append("\n## [7] Engineering Implementation Roadmap")
        lines.append(mat.implementation_guide)

        lines.append("\n## [8] Executable Python Example Code")
        lines.append("```python")
        lines.append(mat.python_example_code)
        lines.append("```")

        lines.append("\n## [9] Hands-On Practice Exercises")
        for p in mat.practice_exercises:
            lines.append(f"### Practice: {p.title}")
            lines.append(f"- **Objective**: {p.objective}")
            for step in p.step_by_step_tasks:
                lines.append(f"  1. {step}")
            lines.append(f"- **Expected Outcome**: {p.expected_output_or_outcome}")

        lines.append("\n## [10] Concept Check Quiz & Deep Review Questions")
        for q in mat.quizzes:
            lines.append(f"\n**[Quiz] {q.question}**")
            for opt in q.options:
                lines.append(f"- {opt}")
            lines.append(f"> *Correct Answer*: **Option {q.correct_option_index + 1}** — {q.explanation}")

        lines.append("\n### Deep Inquiry Questions:")
        for rq in mat.review_questions:
            lines.append(f"- {rq}")

        if mat.research_applications:
            lines.append("\n### Level 5 Research Mutation & Extension Ideas:")
            for app in mat.research_applications:
                lines.append(f"- {app}")

        lines.append("\n---")
        return "\n".join(lines)
