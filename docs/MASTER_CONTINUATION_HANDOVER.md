# AI Research Automation System: Master Continuation & Handover Document

> **문서 목적**: 본 문서는 시스템의 현재 구축 상태(Phase 1 ~ Phase 7), 아키텍처, 실행 규칙, CLI 명령어, 환경 설정 및 다음 단계 계획을 단 하나의 문서로 완전히 파악하여 즉시 작업을 재개할 수 있도록 정리한 마스터 인수인계 문서입니다.

---

## 1. 프로젝트 기본 환경 정보

- **작업 디렉토리**: `D:\16.자동화`
- **Conda 가상환경**: `ai-research-harness` (`C:\Users\Playdata\miniconda3\envs\ai-research-harness\python.exe`)
- **LLM 라우팅 구성 (`HybridLLMRouter`)**:
  - **외부 LLM**: OpenAI API (`.env` 내 `OPENAI_API_KEY`)
    - **Frontier Deep Reasoning & Audit**: `gpt-5.6-sol`, `o3`, `gpt-5.5-pro` (심층 연구, 품질 감사, 가설 검증)
    - **Agentic Coding & Reproduction**: `gpt-5.3-codex`, `gpt-5.4-mini` (재현 코드, 파이썬 의사코드, 벤치마크 구현)
    - **Fast / Cost-Effective General**: `gpt-5.6-luna`, `gpt-5.6-terra`, `gpt-4o-mini` (Scout 탐색, 10초 요약, 섹션 추출)
    - **동적 모델 조회 및 환경변수 오버라이드**: `OPENAI_DEFAULT_MODEL`, `OPENAI_REASONING_MODEL`, `OPENAI_CODING_MODEL` 지원
  - **내부 로컬 LLM**: Ollama (`http://localhost:11434`)
    - 가용 로컬 모델: `qwen2.5:7b`, `qwen2.5:3b`, `qwen2.5-coder:32b`, `llama3.1:8b`, `deepseek-r1:8b`, `deepseek-r1:32b`, `qwen3.6:latest`, `llava:7b`
- **고정 작업 규칙**:
  1. **텍스트 포맷 규칙**: 볼드 서식 사용 시 여는 별표 바로 뒤 공백 금지, 닫는 별표 바로 뒤 공백 필수 (`**강조표현** `). 이모지/이모티콘 사용 금지.
  2. **사용자 직접 테스트 실행 규칙**: 에이전트는 설계, 코드 구현, 계획 문서 작성 및 테스트 가이드 제공만 수행하며, 토큰을 많이 소비하거나 시간이 오래 걸리는 테스트는 사용자가 직접 터미널에서 실행 후 피드백/결과를 전달함.
  3. **문서 업데이트 규칙**: 구현 및 사용자 테스트가 완료되면 해당 차수의 최초 구현 계획 문서(예: `docs/PHASE_X_..._ARCHITECTURE.md`) 하단에 Walkthrough 및 검증 결과를 합쳐서 영구 보존함.

---

## 2. 단계별 완료 현황 요약 (Phase 1 ~ Phase 7)

### Phase 1: Research Data Collection & Context Harvester (`packages/ingestion/`)
- **자연어 컨텍스트 기반 전수 수집 엔진**: 사용자의 연구 주제(Topic) 및 보유 데이터 특성(Data Profile)을 자연어로 입력받아 4개 트랙(주제, 데이터 벤치마크, SOTA 모델, IEEE 저널) 다각도 쿼리로 자동 확장.
- **7대 학술 채널 + Hybrid RAG 전수 수집**: arXiv, Semantic Scholar, OpenAlex, Crossref, PubMed, GitHub, HuggingFace 일괄 탐색.
- **Deduplication & IEEE Fit 스코어링**: 100% 무손실 중복 병합 + Topic Fit(40%) + Data Fit(30%) + Venue Fit(30%) 하이브리드 리랭킹.
- **문서**: [PHASE_1_RESEARCH_DATA_COLLECTION_ARCHITECTURE.md](file:///d:/16.자동화/docs/PHASE_1_RESEARCH_DATA_COLLECTION_ARCHITECTURE.md)

### Phase 2: Paper Intelligence Engine (`packages/intelligence/`)
- **PDF 구조화 엔진**: PDF $\rightarrow$ Text Extraction $\rightarrow$ Section Detection $\rightarrow$ Table Extraction $\rightarrow$ Figure Metadata $\rightarrow$ Structured Document 변환.
- **12대 구조 분석**: Problem, Motivation, Method, Architecture, Dataset, Experiment, Baseline, Metric, Result, Contribution, Limitation, Future Work.
- **3단계 다계층 요약**: 10초 요약, 5분 요약, 30분 Deep Analysis.
- **5차원 정량 평가**: Relevance, Novelty, Technical Depth, Implementation Feasibility, Research Impact Score (1~10점 및 근거 산출).
- **문서**: [PHASE_2_PAPER_INTELLIGENCE_ARCHITECTURE.md](file:///d:/16.자동화/docs/PHASE_2_PAPER_INTELLIGENCE_ARCHITECTURE.md)

### Phase 3: Research Memory & Hybrid RAG (`packages/memory/`)
- **4대 계층 장기 기억 시스템**:
  1. **PostgreSQL / SQLite**: 논문, 저자, 토픽, 실험 결과, 프로젝트 구조화 저장.
  2. **Qdrant Vector DB**: 논문 본문 및 청크 임베딩, 시맨틱 벡터 검색.
  3. **Knowledge Graph (NetworkX/JSON/Neo4j-ready)**: Paper $\rightarrow$ Cites/Uses/Improves/ImplementedBy 지식 그래프.
  4. **Evidence Store**: 주장(Claim) $\rightarrow$ 근거(Evidence) $\rightarrow$ 논문 페이지/섹션/표/단락 앵커링 및 무결성 검증.
- **ResearchMemoryManager & Hybrid RAG**: Vector + Relational + Graph + Evidence 결합 하이브리드 검색.
- **문서**: [PHASE_3_RESEARCH_MEMORY_RAG_ARCHITECTURE.md](file:///d:/16.자동화/docs/PHASE_3_RESEARCH_MEMORY_RAG_ARCHITECTURE.md)

### Phase 4: Multi-Agent Research Core (`packages/agents/`)
- **6대 전문 자율 연구 에이전트**:
  1. `Scout Agent` ([packages/agents/scout/scout_agent.py](file:///d:/16.자동화/packages/agents/scout/scout_agent.py)): 최신 논문 및 오픈소스 기술 탐색 브리핑.
  2. `Paper Analyst Agent` ([packages/agents/paper_analyst/paper_analyst_agent.py](file:///d:/16.자동화/packages/agents/paper_analyst/paper_analyst_agent.py)): 심층 독해, 12차원 구조 분해, 3단 요약 및 5D 평가.
  3. `Evidence Agent` ([packages/agents/evidence/evidence_agent.py](file:///d:/16.자동화/packages/agents/evidence/evidence_agent.py)): 핵심 가설/주장 추출 및 원문 단락 Evidence Store 등록.
  4. `Research Analyst Agent` ([packages/agents/research_analyst/research_analyst_agent.py](file:///d:/16.자동화/packages/agents/research_analyst/research_analyst_agent.py)): 다수 논문 교차 비교, 트렌드 및 미해결 연구 공백(Research Gap) 분석.
  5. `Learning Agent` ([packages/agents/learning/learning_agent.py](file:///d:/16.자동화/packages/agents/learning/learning_agent.py)): 교육용 튜토리얼, 수식 해설, Python 의사코드 및 재현 청사진 작성.
  6. `Reviewer Agent` ([packages/agents/reviewer/reviewer_agent.py](file:///d:/16.자동화/packages/agents/reviewer/reviewer_agent.py)): 허위 사실(Hallucination), 인용 무결성, 논리 오류 감사 및 품질 게이트 판정.
- **문서**: [PHASE_4_MULTI_AGENT_RESEARCH_CORE_ARCHITECTURE.md](file:///d:/16.자동화/docs/PHASE_4_MULTI_AGENT_RESEARCH_CORE_ARCHITECTURE.md)

### Phase 5: Stateful Agent Orchestration (`packages/orchestration/`)
- **CrewAI-Aligned Sequential Workflow**: `Scout` -> `Paper Analyst` -> `Evidence` -> `Research Analyst` -> `Reviewer` (선택: `Learning`).
- **중앙 집중형 `ResearchState`**: 모든 중간 산출물 통합 관리 및 `data/states/<project_id>.json` 자동 체크포인트 영속화.
- **문서**: [PHASE_5_RESEARCH_PROJECT_LIFECYCLE_ARCHITECTURE.md](file:///d:/16.자동화/docs/PHASE_5_RESEARCH_PROJECT_LIFECYCLE_ARCHITECTURE.md)

### Phase 6: Learning Material Generator & Personal Tutor (`packages/tutor/`)
- **8단계 교육 분해 & 10대 산출물**: 요약, 핵심 개념, 용어 설명, 핵심 수식, Architecture 설명, 구현 방법, Python 예제, 실습 과제, Quiz, Review Questions.
- **5대 학습 레벨**: Level 1 (개념 이해), Level 2 (논문 이해), Level 3 (코드 구현), Level 4 (실험 재현), Level 5 (연구 변형).
- **문서**: [PHASE_6_LEARNING_MATERIAL_TUTOR_ARCHITECTURE.md](file:///d:/16.자동화/docs/PHASE_6_LEARNING_MATERIAL_TUTOR_ARCHITECTURE.md)


```powershell
# [1] 전체 통합 단위 테스트 (수집기, 에이전트, 오케스트레이션, 튜터, 연구 공백 분석기)
pytest tests/ -v

# [2] [Phase 1] 사용자 자연어 연구 주제 & 데이터 특성 기반 지능형 문헌 전수 수집
python -m apps.cli.main harvest-papers --topic "Defending LLM agents against stateful prompt drift" --data "Time-series transaction logs with non-stationary noisy labels" --limit 5

# [3] [Phase 7] 연구 공백 분석 및 6차원 아이디어 랭킹 산출
python -m apps.cli.main analyze-research-gaps pap_01a0327a0478_61bd16ce18a5

# [4] [Phase 6] 개인 맞춤형 연구 튜터 자료 생성 (Level 1..5)
python -m apps.cli.main generate-tutor-material pap_01a0327a0478_61bd16ce18a5 --level 1
python -m apps.cli.main generate-tutor-material pap_01a0327a0478_61bd16ce18a5 --level 3

# [5] [Phase 6] 자가진단 퀴즈 실행
python -m apps.cli.main run-tutor-quiz pap_01a0327a0478_61bd16ce18a5

# [6] [Phase 5] 상태 기반 다중 에이전트 자율 연구 파이프라인 가동
python -m apps.cli.main run-stateful-pipeline "multi-agent reinforcement learning"

# [7] 저장된 ResearchState 및 산출물 확인
Get-ChildItem data/states/
Get-ChildItem data/tutor/
Get-ChildItem data/gaps/
Get-ChildItem data/harvest/
```

---

### Phase 8: Large-Scale Multi-Paper Batch Pipeline (`packages/batch/`)
- **Async Parallel PDF Fetcher**: `aiohttp` 기반 다중 PDF 비동기 다운로드 및 레이트 리밋/체크포인트.
- **2-Stage Batch Document Processor**: Tier 1 (12요소 분해 + 수식 파싱 + Evidence 앵커링) / Tier 2 (고속 요약 & 엔티티 추출).
- **Bulk Memory Indexer**: Qdrant Vector DB 배치 삽입, SQLite 일괄 커밋, 지식 그래프 연결.
- **Master Batch Orchestrator**: 100편 일괄 수집 $\rightarrow$ 다운로드 $\rightarrow$ 심층 독해 $\rightarrow$ 대형 비교 매트릭스 도출.
- **문서**: [PHASE_8_LARGE_SCALE_BATCH_INGESTION_ARCHITECTURE.md](file:///d:/16.자동화/docs/PHASE_8_LARGE_SCALE_BATCH_INGESTION_ARCHITECTURE.md)

### Phase 9: Multi-Agent Tooling & MCP Protocol Ecosystem (`packages/tools/`)
- **8대 표준 에이전트 도구 인터페이스**: `search_paper`, `read_paper`, `search_github`, `read_repository`, `search_memory`, `save_memory`, `run_python`, `run_experiment`.
- **중앙 도구 레지스트리**: OpenAI / Ollama Function Calling JSON Schema 자동 변환 및 안전한 서브프로세스 파이썬 샌드박스 실행.
- **문서**: [PHASE_9_AGENT_TOOLS_MCP_ARCHITECTURE.md](file:///d:/16.자동화/docs/PHASE_9_AGENT_TOOLS_MCP_ARCHITECTURE.md)

### Phase 10: Interactive AI Research Dashboard (`apps/dashboard/`)
- **프리미엄 반응형 Web UI**: Research Overview, Paper Explorer, D3.js 기반 Research Graph, Experiment Dashboard 4대 뷰.
- **FastAPI 백엔드 API**: `/api/overview`, `/api/papers`, `/api/graph`, `/api/experiments` 실시간 쿼리.
- **문서**: [PHASE_10_RESEARCH_DASHBOARD_ARCHITECTURE.md](file:///d:/16.자동화/docs/PHASE_10_RESEARCH_DASHBOARD_ARCHITECTURE.md)

### Phase 11: Flight Telemetry Ingestion & Research-to-Code Pipeline (`packages/telemetry/`, `packages/research_to_code/`)
- **비행 텔레메트리 전처리 & 결함 주입**: Pixhawk/Speedybee ZIP 원천 로그 검사, 표준 정규화, 물리 법칙 기반 4단계 센서 열화 주입기.
- **4단계 Research-to-Code**: 오픈소스 레포 탐색 $\rightarrow$ 코드 6대 심층 분석 $\rightarrow$ 실행 환경(Conda/Docker) 자동 생성 $\rightarrow$ 재현 지표(Claimed vs Observed) 정량 대조.
- **문서**: [PHASE_11_RESEARCH_TO_CODE_ARCHITECTURE.md](file:///d:/16.자동화/docs/PHASE_11_RESEARCH_TO_CODE_ARCHITECTURE.md)

### Phase 12: Autonomous Experiment Agent (`packages/experimentation/`)
- **실험 계획 자동 수립 (Planner)**: RQ & 핵심 가설 기반 모델군(Baseline/SOTA), 텔레메트리 벤치마크, 지표 매핑.
- **PyTorch/GPU 실행 엔진 (Executor)**: 하드웨어 감지, 학습 루프, 체크포인트 저장, 검증 오차 계산.
- **MLflow 호환 추적기 (Tracker)**: experiment_id, hyperparameters, metrics, runtime, GPU 정보 영구 기록.
- **문서**: [PHASE_12_EXPERIMENT_AGENT_ARCHITECTURE.md](file:///d:/16.자동화/docs/PHASE_12_EXPERIMENT_AGENT_ARCHITECTURE.md)

### Phase 13: Reviewer & Verification Agent (`packages/verification/`)
- **논문 주장 앵커링 & 코드 4단계 검증**: 원문 PDF 페이지/표 정밀 앵커링, Syntax/Unit/Integration/Runtime 무결성 검증.
- **통계적 유의성 & IEEE 동료평가**: t-test ($p < 0.01$) 및 신뢰구간 검정, 5대 평가 스코어카드 및 최종 `STRONG_ACCEPT` 판정.
- **문서**: [PHASE_13_REVIEWER_VERIFICATION_AGENT_ARCHITECTURE.md](file:///d:/16.자동화/docs/PHASE_13_REVIEWER_VERIFICATION_AGENT_ARCHITECTURE.md)

---

## 3. 터미널 테스트 및 검증 명령어 세트

터미널(PowerShell)에서 아래 명령어를 실행하여 각 기능을 검증할 수 있습니다.

```powershell
# [1] 전체 통합 단위 테스트 (수집기, 에이전트, 오케스트레이션, 튜터, 연구 공백, 대용량 배치, 에이전트 도구)
pytest tests/ -v

# [2] [Phase 8 신규] 100+편 대용량 원클릭 배치 수집 -> 다운로드 -> 2단계 심층 독해 -> 대형 갭 매트릭스 실행
python -m apps.cli.main run-batch-pipeline --topic "AI drone motor fault prediction" --data "Time-series vibration sensor logs" --count 5

# [3] [Phase 1] 사용자 자연어 연구 주제 & 데이터 특성 기반 지능형 문헌 전수 수집
python -m apps.cli.main harvest-papers --topic "Defending LLM agents against stateful prompt drift" --data "Time-series transaction logs with non-stationary noisy labels" --limit 5

# [4] [Phase 7] 연구 공백 분석 및 6차원 아이디어 랭킹 산출
python -m apps.cli.main analyze-research-gaps pap_01a0327a0478_61bd16ce18a5

# [5] [Phase 6] 개인 맞춤형 연구 튜터 자료 생성 (Level 1..5)
python -m apps.cli.main generate-tutor-material pap_01a0327a0478_61bd16ce18a5 --level 1

# [6] [Phase 6] 자가진단 퀴즈 실행
python -m apps.cli.main run-tutor-quiz pap_01a0327a0478_61bd16ce18a5

# [7] [Phase 5] 상태 기반 다중 에이전트 자율 연구 파이프라인 가동
python -m apps.cli.main run-stateful-pipeline "multi-agent reinforcement learning"

# [8] 저장된 배치 체크포인트 및 산출물 확인
Get-ChildItem data/batch_runs/
Get-ChildItem data/raw/pdfs/
Get-ChildItem data/states/
```

---

## 4. 진행 순서 원칙 및 다음 작업

> **핵심 진행 원칙**: 단일 논문 기초 파이프라인(Phase 1~7) 및 100+편 대용량 배치 심층 독해 파이프라인(Phase 8) 완비.

### 다음 단계 후보
1. **Interactive Web UI / Dashboard**: Next.js / Fastify 기반 연구 대시보드, 논문 PDF 뷰어 및 인터랙티브 튜터/갭 시각화 UI.
2. **Autonomous LaTeX Draft Generator**: 1위로 선정된 연구 제안서 및 100편 분석 결과를 바탕으로 IEEE 저널 형식의 LaTeX 논문 초안 자율 생성.


