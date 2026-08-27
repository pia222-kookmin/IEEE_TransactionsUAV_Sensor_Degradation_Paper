"""Master Batch Research Pipeline Orchestrator (Phase 8)."""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from packages.batch.fetcher import AsyncPdfFetcher
from packages.batch.indexer import BatchMemoryIndexer
from packages.batch.models import (
    BatchPaperItem,
    BatchProcessingSummary,
    BatchRunConfig,
    BatchRunState,
    PaperProcessingTier,
)
from packages.batch.processor import BatchDocumentProcessor
from packages.gap_analyzer.analyzer import ResearchGapAgent
from packages.ingestion.engine.context_harvester import ContextAwareLiteratureHarvester
from packages.ingestion.models.research_context import ResearchContextInput
from packages.memory.memory_manager import ResearchMemoryManager


class BatchResearchPipeline:
    """End-to-End Orchestrator for Large-Scale (100+ Papers) Harvesting, Full-Text Reading, and Gap Synthesis."""

    def __init__(
        self,
        memory_manager: Optional[ResearchMemoryManager] = None,
        checkpoint_dir: str = "data/batch_runs",
    ):
        self.memory = memory_manager or ResearchMemoryManager()
        self.checkpoint_dir = checkpoint_dir
        os.makedirs(self.checkpoint_dir, exist_ok=True)

        self.harvester = ContextAwareLiteratureHarvester(memory_manager=self.memory)
        self.fetcher = AsyncPdfFetcher()
        self.processor = BatchDocumentProcessor()
        self.indexer = BatchMemoryIndexer(memory_manager=self.memory)
        self.gap_agent = ResearchGapAgent(memory_manager=self.memory)

    def close(self) -> None:
        self.memory.close()

    def _save_state(self, state: BatchRunState) -> None:
        """Persists batch progress checkpoint to JSON file."""
        state.updated_at = datetime.now(timezone.utc).isoformat()
        filepath = os.path.join(self.checkpoint_dir, f"{state.run_id}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(state.model_dump_json(indent=2))

    def run_pipeline(self, config: BatchRunConfig) -> BatchProcessingSummary:
        """Executes full batch lifecycle: Harvest -> Download -> 2-Stage Deep Read -> Index -> Gap Matrix."""
        run_id = f"batch_{uuid.uuid4().hex[:10]}"
        now_str = datetime.now(timezone.utc).isoformat()

        state = BatchRunState(
            run_id=run_id,
            created_at=now_str,
            updated_at=now_str,
            status="harvesting",
            config=config,
            papers=[],
        )
        self._save_state(state)

        # 1. Context-Aware Multi-Source Harvesting
        print(f"\n[Stage 1/5] Global Literature Harvesting & Lossless Deduplication...", flush=True)
        ctx_input = ResearchContextInput(
            topic_description=config.topic_description,
            data_characteristics=config.data_characteristics,
            target_venue="IEEE Transactions / Top-Tier AI",
            max_papers=config.target_count,
        )
        harvest_res = self.harvester.harvest_all(ctx_input)

        batch_papers: List[BatchPaperItem] = []
        for p in harvest_res.final_curated_papers:
            batch_papers.append(
                BatchPaperItem(
                    paper_id=p.paper_id,
                    title=p.title,
                    pdf_url=p.pdf_url,
                    overall_score=p.score.composite_score,
                )
            )

        # 2. Assign 2-Stage Processing Tiers (Tier 1 vs Tier 2)
        batch_papers = self.processor.assign_tiers(batch_papers, tier1_ratio=config.tier1_ratio)
        state.papers = batch_papers
        state.status = "downloading"
        self._save_state(state)
        t1_count = sum(1 for p in batch_papers if p.tier == PaperProcessingTier.TIER_1_CORE)
        t2_count = sum(1 for p in batch_papers if p.tier == PaperProcessingTier.TIER_2_BACKGROUND)
        print(f"[+] Curated {len(batch_papers)} Unique Candidate Papers (Tier 1 Core: {t1_count}, Tier 2 Background: {t2_count})", flush=True)

        # 3. Async Parallel PDF Fetching
        print(f"\n[Stage 2/5] Parallel High-Throughput PDF Downloader (Max Concurrency: {config.max_concurrency})...", flush=True)
        batch_papers = self.fetcher.download_batch_sync(batch_papers, max_concurrency=config.max_concurrency)
        state.papers = batch_papers
        state.total_downloaded = sum(1 for p in batch_papers if p.download_status in ["downloaded", "cached"])
        state.status = "processing"
        self._save_state(state)
        print(f"[+] Download Finished: {state.total_downloaded}/{len(batch_papers)} PDFs Cached", flush=True)

        # 4. 2-Stage Deep Reading & Factor Breakdown
        print(f"\n[Stage 3/5] 2-Stage Deep Reading & 12-Factor Structural Intelligence Extraction...", flush=True)
        batch_papers = self.processor.process_batch(batch_papers)
        state.papers = batch_papers
        state.total_parsed = sum(1 for p in batch_papers if p.parse_status == "parsed")
        state.status = "indexing"
        self._save_state(state)
        print(f"[+] Deep Reading Finished: {state.total_parsed} Papers Analyzed", flush=True)

        # 5. Bulk Memory Indexing (Vector DB + SQLite + Graph)
        print(f"\n[Stage 4/5] Multi-Relational Knowledge Graph & Vector DB Bulk Indexing...", flush=True)
        batch_papers = self.indexer.index_batch(batch_papers)
        state.papers = batch_papers
        state.total_indexed = sum(1 for p in batch_papers if p.index_status == "indexed")
        state.status = "gap_synthesis"
        self._save_state(state)
        print(f"[+] Indexing Finished: {state.total_indexed} Papers Indexed", flush=True)

        # 6. Multi-Paper Cross-Gap Synthesis & Master Matrix
        print(f"\n[Stage 5/5] Multi-Paper Cross-Comparison & 4-Stage Research Gap Synthesis...", flush=True)
        paper_ids = [p.paper_id for p in batch_papers]
        gap_report = self.gap_agent.analyze(paper_ids=paper_ids, topic=config.topic_description)
        gap_md = self.gap_agent.render_markdown_report(gap_report)

        state.status = "completed"
        self._save_state(state)

        # 7. Render Master Batch Report
        summary_lines = [
            f"# Autonomous AI Research OS: Large-Scale Literature Ingestion & Gap Synthesis Report",
            f"> **Run ID**: `{run_id}` | **Target Count**: {len(batch_papers)} | **Status**: `COMPLETED`\n",
            "---",
            "\n## [1] Batch Ingestion Statistics",
            f"- **Topic**: {config.topic_description}",
            f"- **Data Profile**: {config.data_characteristics}",
            f"- **Total Target Papers**: {len(batch_papers)}",
            f"- **Tier 1 (Core 12-Factor Deep Read)**: {t1_count} papers",
            f"- **Tier 2 (Background Context)**: {t2_count} papers",
            f"- **Successfully Downloaded/Cached**: {state.total_downloaded}",
            f"- **Indexed in Vector DB & Graph**: {state.total_indexed}",
            "\n## [2] Processed Papers Roster",
            "| Paper ID | Title | Tier | Download | Parse | Index |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ]

        for p in batch_papers:
            summary_lines.append(
                f"| `{p.paper_id[:16]}` | **{p.title[:40]}...** | `{p.tier.value}` | "
                f"[{p.download_status.upper()}] | [{p.parse_status.upper()}] | [{p.index_status.upper()}] |"
            )

        summary_lines.append("\n" + gap_md)
        final_md = "\n".join(summary_lines)

        # Save Markdown Report
        report_path = os.path.join(self.checkpoint_dir, f"{run_id}_summary.md")
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(final_md)

        return BatchProcessingSummary(
            run_id=run_id,
            topic=config.topic_description,
            total_targeted=len(batch_papers),
            tier1_core_count=t1_count,
            tier2_background_count=t2_count,
            successful_downloads=state.total_downloaded,
            successful_indexed=state.total_indexed,
            comparison_matrix_rows=len(gap_report.matrix.rows),
            report_markdown=final_md,
        )
