"""Learning Agent for Study Materials, Tutorials, and Implementation Guides (Phase 4.5).

Generates beginner-to-expert tutorials, algorithmic pseudocode, and actionable code reproduction guides.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from packages.agents.base import AgentExecutionResult, BaseResearchAgent
from packages.intelligence.extractors.llm_provider import HybridLLMRouter
from packages.memory.memory_manager import ResearchMemoryManager


class LearningAgent(BaseResearchAgent):
    """Learning Agent specialized in educational synthesis, tutorials, and reproduction blueprints."""

    def __init__(
        self,
        llm_router: Optional[HybridLLMRouter] = None,
        memory_manager: Optional[ResearchMemoryManager] = None,
    ):
        super().__init__(
            name="LearningAgent",
            role="study_materials_and_implementation_guides",
            llm_router=llm_router,
            memory_manager=memory_manager,
        )

    def run(self, paper_id: str, focus_area: Optional[str] = "full_implementation", **kwargs) -> AgentExecutionResult:
        """Generates conceptual tutorial and step-by-step implementation blueprint for a target paper."""
        self.log_step("learning_start", "initialize_learning_guide", {"paper_id": paper_id, "focus_area": focus_area})

        # 1. Fetch paper details and analysis
        paper_data = self.memory.relational.get_paper(paper_id)
        if not paper_data:
            # Try searching memory
            rag_res = self.memory.search_hybrid(paper_id, top_k=1)
            title = rag_res.context_items[0].title if rag_res.context_items else paper_id
            abstract = rag_res.context_items[0].content if rag_res.context_items else ""
        else:
            title = paper_data["title"]
            abstract = paper_data.get("abstract", "")

        self.log_step("load_context", "gather_paper_context", {"title": title})

        # 2. Generate Educational & Implementation Blueprint using LearningMaterialGenerator
        level = kwargs.get("level", 2)
        try:
            from packages.tutor.generator import LearningMaterialGenerator
            generator = LearningMaterialGenerator(llm_router=self.router, memory_manager=self.memory)
            material = generator.generate_material(paper_id=paper_id, level=level)
            rendered_md = generator.render_markdown_report(material)
            self.log_step("generate_tutor_material", "generator_engine", {"level": level, "material_length": len(rendered_md)})
            
            return AgentExecutionResult(
                agent_name=self.name,
                role=self.role,
                success=True,
                data={
                    "paper_id": paper_id,
                    "title": material.title,
                    "level": material.level.value,
                    "material_object": material.model_dump(mode="json"),
                    "tutorial_and_blueprint": rendered_md,
                },
                trace=self.trace,
            )
        except Exception as e:
            self.log_step("generate_tutor_material_error", "fallback", {"error": str(e)}, status="warning")
            fallback_guide = f"# Learning Guide: {title}\n1. Understand problem statement.\n2. Review equations.\n3. Execute tests."
            return AgentExecutionResult(
                agent_name=self.name,
                role=self.role,
                success=True,
                data={
                    "paper_id": paper_id,
                    "title": title,
                    "focus_area": focus_area,
                    "tutorial_and_blueprint": fallback_guide,
                },
                trace=self.trace,
            )
