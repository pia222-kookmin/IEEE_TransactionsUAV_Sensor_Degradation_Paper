"""Scientific Structure, Multi-Tier Summary, and Paper Evaluation Models (Phase 2)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class EvidenceQuote(BaseModel):
    """Grounding text quote connecting an analytical claim to raw document location."""
    section_name: str
    quote_text: str
    page_number: Optional[int] = None


# 2.2 논문 구조 분석 (12개 핵심 항목)
class ScientificStructure(BaseModel):
    """12 core structural dimensions extracted from a scientific paper."""
    paper_id: str
    problem: str = Field(description="1. 핵심 연구 문제 정의")
    motivation: str = Field(description="2. 연구 동기 및 기존 접근의 한계")
    method: str = Field(description="3. 제안 방법론의 핵심 아이디어")
    architecture: str = Field(description="4. 모델/시스템 아키텍처 및 파이프라인")
    dataset: List[str] = Field(default_factory=list, description="5. 사용된 벤치마크 및 데이터셋")
    experiment: str = Field(description="6. 실험 설계 및 평가 환경")
    baseline: List[str] = Field(default_factory=list, description="7. 비교 대상 베이스라인 모델/알고리즘")
    metric: List[str] = Field(default_factory=list, description="8. 주요 평가 지표 (Accuracy, F1, Latency 등)")
    result: str = Field(description="9. 정량적/정성적 주요 실험 결과")
    contribution: List[str] = Field(default_factory=list, description="10. 주요 기여점 (1~3개)")
    limitation: List[str] = Field(default_factory=list, description="11. 연구의 한계점 및 가정")
    future_work: List[str] = Field(default_factory=list, description="12. 제안된 향후 연구 방향")
    evidence_spans: Dict[str, List[EvidenceQuote]] = Field(
        default_factory=dict, description="항목별 원문 인용 근거"
    )
    analyzed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    model_used: Optional[str] = None


# 2.3 3단계 논문 요약 (Multi-Tier Summary)
class MultiTierSummary(BaseModel):
    """3-tier multi-level scientific summary."""
    paper_id: str
    summary_10s: str = Field(description="10초 요약: 핵심 기여 및 문제 해결 1~2줄 TL;DR")
    summary_5m: str = Field(description="5분 요약: 문제 정의, 제안 기여, 주요 실험 결과, 한계점 Executive Summary")
    summary_30m: str = Field(description="30분 심층 분석: 수식/알고리즘 분해, 베이스라인 비교표, 실험 프로토콜, 비판적 고찰")
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    model_used: Optional[str] = None


# 2.4 5개 차원 논문 평가 (5-Dimensional Evaluation)
class DimensionScore(BaseModel):
    score: float = Field(ge=0.0, le=100.0, description="0.0 ~ 100.0 점수")
    rationale: str = Field(description="점수 산출 근거 및 비판적 평가")


class PaperEvaluation(BaseModel):
    """5-dimensional rigorous scientific evaluation."""
    paper_id: str
    relevance: DimensionScore = Field(description="1. 연구 주제 적합성 및 당면 과제 부합도")
    novelty: DimensionScore = Field(description="2. 기존 선행 연구 대비 신규성 및 독창성")
    technical: DimensionScore = Field(description="3. 기술적 타당성, 수학적/실험적 엄밀성")
    implementation: DimensionScore = Field(description="4. 구현 용이성, 오픈소스/재현 가능성")
    research_impact: DimensionScore = Field(description="5. 학술적 기여도 및 산업적 파급 효과")
    overall_score: float = Field(ge=0.0, le=100.0, description="가중 종합 평가 점수 (0~100)")
    key_strengths: List[str] = Field(default_factory=list, description="논문의 주요 강점")
    key_weaknesses: List[str] = Field(default_factory=list, description="논문의 주요 약점/주의점")
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    model_used: Optional[str] = None
