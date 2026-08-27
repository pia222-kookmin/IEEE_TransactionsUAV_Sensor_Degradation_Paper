# Phase 2: Paper Intelligence Engine Architecture

## 1. 개요 (Overview)
수집된 학술 논문 및 PDF 원본 아티팩트를 AI가 읽고 구조화하여 12개 핵심 연구 구조를 분해하고, 3단계 다차원 요약과 5개 차원의 엄밀한 학술 평가를 수행하는 Paper Intelligence 엔진의 명세서입니다.

---

## 2. 세부 컴포넌트 구조

### 2.1 PDF 처리 파이프라인 (PDF Processing)
- **처리 흐름**: `PDF` $\rightarrow$ `Text Extraction` $\rightarrow$ `Section Detection` $\rightarrow$ `Table Extraction` $\rightarrow$ `Figure Metadata` $\rightarrow$ `Structured Document`
- **구현 모듈**: `packages/intelligence/pdf/parser.py`, `packages/intelligence/models/structured_document.py`
- **주요 기능**:
  - 2단(Two-column) 학술 PDF 텍스트 블록 정렬 및 추출 (`PyMuPDF` / `pypdf` 지원)
  - 정규식 및 타이포그래피 휴리스틱 기반 섹션 자동 분할 (`abstract`, `introduction`, `method`, `experiments`, `results`, `limitations`, `conclusion`)
  - 표(`Table \d+`) 및 그림(`Figure \d+`) 캡션 메타데이터 추출

### 2.2 논문 구조 분석 (Scientific Structure Extraction)
- **구현 모듈**: `packages/intelligence/extractors/structure_extractor.py`
- **12대 핵심 항목**:
  1. `Problem`: 해결하려는 핵심 연구 문제
  2. `Motivation`: 연구 동기 및 기존 접근의 한계
  3. `Method`: 제안 방법론의 핵심 아이디어
  4. `Architecture`: 모델/시스템 아키텍처 및 파이프라인
  5. `Dataset`: 사용된 벤치마크 및 데이터셋
  6. `Experiment`: 실험 설계 및 평가 환경
  7. `Baseline`: 비교 대상 베이스라인 모델/알고리즘
  8. `Metric`: 주요 평가 지표 (Accuracy, F1, Latency 등)
  9. `Result`: 정량적/정성적 주요 실험 결과
  10. `Contribution`: 주요 기여점 (1~3개)
  11. `Limitation`: 연구의 한계점 및 가정
  12. `Future Work`: 제안된 향후 연구 방향
- **원문 근거 연동**: 각 항목별 `EvidenceQuote` / `EvidenceSpan`을 생성하여 원문 섹션과 페이지를 연결.

### 2.3 3단계 논문 요약 (Multi-Tier Summary)
- **구현 모듈**: `packages/intelligence/extractors/summarizer.py`
- **3대 요약 계층**:
  - **10초 요약 (10s TL;DR)**: 핵심 기여 및 문제 해결 1~2줄 요약 (로컬 Ollama / Qwen 연동)
  - **5분 요약 (5m Executive Summary)**: 문제 정의, 제안 기여, 주요 실험 결과, 한계점 Executive Summary
  - **30분 심층 분석 (30m Deep Analysis)**: 수식/알고리즘 분해, 베이스라인 비교표, 실험 프로토콜, 비판적 고찰

### 2.4 5개 차원 논문 평가 (5-Dimensional Evaluation)
- **구현 모듈**: `packages/intelligence/extractors/evaluator.py`
- **5대 평가 차원 (각 0.0 ~ 100.0점 및 Rationale 산출)**:
  1. `Relevance Score`: 연구 주제 적합성 및 당면 과제 부합도
  2. `Novelty Score`: 기존 선행 연구 대비 신규성 및 독창성
  3. `Technical Score`: 기술적 타당성, 수학적/실험적 엄밀성
  4. `Implementation Score`: 구현 용이성, 오픈소스/재현 가능성
  5. `Research Impact Score`: 학술적 기여도 및 산업적 파급 효과
- **가중 종합 점수 (`Overall Score`)** 및 주요 강점/약점 도출.

### 2.5 하이브리드 LLM 라우팅 아키텍처 (Hybrid LLM Router)
- **구현 모듈**: `packages/intelligence/extractors/llm_provider.py`
- **계층 정책**:
  - **Tier 1 (로컬 Ollama)**: 10초 요약, 섹션 추출, 키워드 정제 등 경량 작업 (비용 0원, 무제한)
  - **Tier 2 (외부 OpenAI)**: 30분 심층 분석, 5대 학술 평가 등 고난이도 추론 작업
  - **Tier 3 (Rule-Based Fallback)**: 네트워크/API 장애 시 결정론적 휴리스틱 폴백

---

## 3. Implementation Walkthrough & Verification (구현 및 검증 결과)

### 3.1 구현 완료 모듈
- **PDF Parser (`packages/intelligence/pdf/parser.py`)**: 2단 레이아웃 정렬, 정규식 섹션 감지, 표/그림 캡션 추출
- **12-Factor Structure Extractor (`packages/intelligence/extractors/structure_extractor.py`)**: 12개 구조 요소 추출 및 `EvidenceQuote` 원문 접지
- **3-Tier Multi-Level Summarizer (`packages/intelligence/extractors/summarizer.py`)**: 10초 TL;DR, 5분 Executive Summary, 30분 Deep Analysis 생성
- **5-Dimensional Paper Evaluator (`packages/intelligence/extractors/evaluator.py`)**: 5개 차원(0~100점) 및 종합 점수, 강점/약점 평가
- **Hybrid LLM Router (`packages/intelligence/extractors/llm_provider.py`)**: 로컬 Ollama (`qwen2.5`) + OpenAI (`gpt-4o`/`gpt-4o-mini`) 자동 라우팅
- **Paper Intelligence Facade (`packages/intelligence/engine.py`)**: 단일 인터페이스 및 SQLite/메모리 저장소 동기화

### 3.2 CLI 명령어 및 실 논문 분석 검증
- `python -m apps.cli.main llm-status`: 로컬 Ollama 모델 및 OpenAI 연동 상태 점검
- `python -m apps.cli.main analyze-paper <paper_id>`: PDF 다운로드/파싱, 12개 구조 추출, 3단계 요약, 5대 평가 종합 보고서 출력
- `python -m apps.cli.main summarize-paper <paper_id> [10s|5m|30m|all]`: 요약 계층별 출력
- `python -m apps.cli.main evaluate-paper <paper_id>`: 5대 차원 평가 및 점수 출력

