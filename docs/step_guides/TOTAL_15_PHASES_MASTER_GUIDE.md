# AI Research Harness: 전체 15단계 마스터 검증 & 실행 가이드

> **문서 목적**: AI Research Automation System (AI Research Harness)의 전체 15개 파이프라인 단계(Phase 1 ~ Phase 15)의 역할, 실행 명령어, 산출물 경로 및 확인 방법을 단일 마스터 문서로 집대성한 가이드입니다.

---

## 전체 15단계 파이프라인 조감도

```mermaid
flowchart TD
    subgraph S1 ["1. 지식 수집 및 프록시 연동 (Data Acquisition)"]
        P15["Phase 15. 도서관 프록시 세션 연동\n(IEEE/ScienceDirect 유료 논문 PDF 권한 확보)"]
        P1["Phase 1. 지능형 쿼리 확장 & 문헌 수집\n(4트랙 쿼리 확장, 중복 제거, IEEE Fit 랭킹)"]
        P8["Phase 8. 100+편 대용량 배치 다운로드\n(비동기 병렬 다운로드 & PDF 캐시 구축)"]
    end

    subgraph S2 ["2. 논문 심층 독해 & 장기 기억 (Intelligence & Memory)"]
        P2["Phase 2. 논문 심층 독해 & 12요소 분해\n(Problem, Method 등 12요소 분해, 3단 요약, 5D 평가)"]
        P3["Phase 3. 4대 계층 장기 기억 & 증거 앵커링\n(Qdrant 벡터, SQLite, 지식 그래프, Evidence Store)"]
    end

    subgraph S3 ["3. 다중 에이전트 & 연구 공백 (Agents & Gap Analysis)"]
        P4["Phase 4. 6대 자율 연구 에이전트\n(Scout, Analyst, Evidence, Reviewer 등 협업)"]
        P5["Phase 5. 상태 기반 오케스트레이션\n(ResearchState 중앙 관리 & 체크포인트 영속화)"]
        P6["Phase 6. 개인 연구 튜터 & 교육 패키지\n(Level 1~5 맞춤 강의록 & PyTorch 코드 생성)"]
        P7["Phase 7. 연구 공백 탐색 & 6차원 랭킹\n(7대 요소 매트릭스, RQ 생성, 1위 연구 제안서)"]
    end

    subgraph S4 ["4. 실험, 재현성 및 무결성 검증 (Code & Experimentation)"]
        P9["Phase 9. 8대 표준 에이전트 도구 & MCP\n(도구 레지스트리, 파이썬/실험 실행)"]
        P10["Phase 10. 인터랙티브 웹 대시보드\n(Paper Explorer, D3.js 지식그래프 시각화)"]
        P11["Phase 11. Research-to-Code & 텔레메트리\n(비행 로그 전처리, 센서 결함 주입, Conda/Docker 생성)"]
        P12["Phase 12. Autonomous Experiment Agent\n(PyTorch 멀티 모델 학습, +54.9% SOTA 벤치마크)"]
        P13["Phase 13. Reviewer & 무결성 검증\n(원문 앵커링, 코드 무결성, p<0.01 통계, IEEE 동료평가)"]
    end

    subgraph S5 ["5. 최종 학술 논문 출판 (Paper Synthesis)"]
        P14["Phase 14. IEEE Transactions 학술 논문 자동 생성\n(1위 제안서+실증 지표 기반 Full Paper 및 BibTeX 완성)"]
    end

    P15 --> P1 --> P8 --> P2 --> P3 --> P4 --> P5 --> P7 --> P11 --> P12 --> P13 --> P14
    P3 --> P6
    P4 --> P9
    P3 --> P10
```

---

## 1단계 : 지능형 쿼리 확장 & 다중 학술 문헌 전수 수집 (Context Harvester)
- **담당 모듈**: `packages/ingestion/`
- **역할 및 기능**: 자연어 연구 주제와 보유 데이터 특성을 바탕으로 4개 트랙(주제, 데이터, 베이스라인, 목표 저널) 쿼리를 자동 확장하고, arXiv/Semantic Scholar/OpenAlex 등에서 전수 수집 후 SimHash/DOI 기반 무손실 중복 제거 및 IEEE Fit 스코어링을 수행합니다.
- **실행 명령어**:
  ```powershell
  python -m apps.cli.main harvest-papers --topic "sensor degradation, UAV navigation" --data "IMU telemetry" --limit 10
  ```
- **주요 산출물**: `data/harvest/harv_<해시ID>.md` (수집 보고서)
- **확인 방법**:
  ```powershell
  Get-ChildItem data/harvest/
  Get-Content (Get-ChildItem data/harvest/*.md | Select-Object -Last 1).FullName
  ```

---

## 2단계 : 논문 심층 독해 & 12요소 분해 (Paper Intelligence Engine)
- **담당 모듈**: `packages/intelligence/`
- **역할 및 기능**: 수집된 논문 및 원본 PDF를 읽고 12대 핵심 구조(Problem, Method, Dataset, Limitation 등)로 분해하며, 3단계 요약(10s TL;DR, 5m Executive Summary, 30m Deep Analysis)과 5차원 학술 평가(Relevance, Novelty, Rigor 등)를 수행합니다.
- **실행 명령어**:
  ```powershell
  python -m apps.cli.main analyze-paper <paper_id>
  python -m apps.cli.main summarize-paper <paper_id> 10s
  python -m apps.cli.main evaluate-paper <paper_id>
  ```
- **주요 산출물**: `data/research_harness.db` (SQLite DB), `data/evidence_store.json`, 콘솔 리포트
- **확인 방법**:
  ```powershell
  python -m apps.cli.main analyze-paper pap_s2_073236e43aa0f404b1f2431a41600c947bc32e1f
  ```

---

## 3단계 : 4대 계층 장기 기억 & 증거 앵커링 (Research Memory & RAG)
- **담당 모듈**: `packages/memory/`
- **역할 및 기능**: 분해된 논문 정보를 4대 계층으로 영구 보관합니다:
  1. **Qdrant Vector DB**: 논문 본문 및 청크 벡터 임베딩 (의미론적 검색)
  2. **SQLite DB**: 정형 메타데이터 및 12요소 구조 데이터
  3. **Knowledge Graph (`NetworkX`)**: 논문-기법-데이터셋 간 관계망 그래프
  4. **Evidence Store**: 주장(Claim)과 원문 단락/페이지 간 1:1 무결성 앵커링
- **실행 명령어**:
  ```powershell
  python -m apps.cli.main rebuild-knowledge-base
  ```
- **주요 산출물**:
  - `data/research_harness.db`
  - `data/vector_store.json`
  - `data/knowledge_graph.json`
  - `data/evidence_store.json`
- **확인 방법**:
  ```powershell
  Get-Item data/research_harness.db, data/vector_store.json, data/knowledge_graph.json, data/evidence_store.json
  ```

---

## 4단계 : 6대 자율 연구 에이전트 (Multi-Agent Core)
- **담당 모듈**: `packages/agents/`
- **역할 및 기능**: 독립된 역할을 가진 6대 AI 에이전트가 협업하여 연구 작업을 분담합니다:
  - **Scout Agent**: 문헌 및 외부 레포 탐색
  - **Paper Analyst Agent**: 12요소 심층 분석 및 비판적 독해
  - **Evidence Agent**: 원문 단락 인용 및 팩트체크 증거 접지
  - **Research Analyst Agent**: 연구 공백 도출 및 가설 수립
  - **Learning Agent**: 맞춤형 튜터링 자료 생성
  - **Reviewer Agent**: 논문 및 코드 무결성 검증
- **실행 명령어**:
  ```powershell
  pytest tests/test_agents.py -v
  ```
- **주요 산출물**: `logs/research_audit.log` (에이전트 상태 전이 및 협업 로그)
- **확인 방법**:
  ```powershell
  Get-Content logs/research_audit.log -Tail 30
  ```

---

## 5단계 : 상태 기반 다중 에이전트 오케스트레이션 (ResearchState Engine)
- **담당 모듈**: `packages/orchestration/`
- **역할 및 기능**: `ResearchState` 중앙 상태 엔진을 기반으로 CrewAI 순차/계층 워크플로우를 통제하고, 모든 연구 생애주기 변경 사항을 불변 JSON 체크포인트로 실시간 영속화합니다.
- **실행 명령어**:
  ```powershell
  python -m apps.cli.main run-stateful-pipeline "UAV fault-tolerant navigation"
  ```
- **주요 산출물**: `data/states/state_<timestamp>.json`
- **확인 방법**:
  ```powershell
  Get-ChildItem data/states/
  Get-Content (Get-ChildItem data/states/*.json | Select-Object -Last 1).FullName
  ```

---

## 6단계 : 개인 맞춤형 연구 튜터 & 교육 패키지 (Personal Research Tutor)
- **담당 모듈**: `packages/tutor/`
- **역할 및 기능**: 8단계 교육 분해(입문 비유 $\rightarrow$ 아키텍처 $\rightarrow$ 수식 $\rightarrow$ 코드 실습)를 통해 연구자의 수준에 맞춘 Level 1(개념 이해) ~ Level 3(PyTorch 실습 코드) ~ Level 5(연구 변형) 맞춤 강의록과 퀴즈를 생성합니다.
- **실행 명령어**:
  ```powershell
  python -m apps.cli.main generate-tutor-material <paper_id> --level 3
  ```
- **주요 산출물**: `data/tutor/tutor_<paper_id>_level<N>.md`
- **확인 방법**:
  ```powershell
  Get-ChildItem data/tutor/
  Get-Content (Get-ChildItem data/tutor/*.md | Select-Object -Last 1).FullName
  ```

---

## 7단계 : 연구 공백 탐색 & 6차원 아이디어 랭킹 (Research Gap Agent)
- **담당 모듈**: `packages/gap_analyzer/`
- **역할 및 기능**: 7대 요소(Problem, Method, Dataset 등) 비교 매트릭스를 구축하고, 4단계 Gap 감지(Data, Method, Evaluation, Scale)를 거쳐 조합형 RQ(Research Question)를 생성한 후 6차원 가중 랭킹을 통해 최상위 1위 연구 제안서를 발행합니다.
- **실행 명령어**:
  ```powershell
  python -m apps.cli.main analyze-research-gaps <paper_id_1> <paper_id_2>
  ```
- **주요 산출물**: `data/gaps/gap_analysis_<id>.md` (1위 연구 제안서 포함 리포트)
- **확인 방법**:
  ```powershell
  Get-ChildItem data/gaps/
  Get-Content (Get-ChildItem data/gaps/*.md | Select-Object -Last 1).FullName
  ```

---

## 8단계 : 100+편 대용량 원클릭 배치 파이프라인 (Batch Pipeline)
- **담당 모듈**: `packages/batch/`
- **역할 및 기능**: 100편 이상의 대용량 문헌을 `aiohttp` 비동기 병렬 방식으로 다운로드하고, Tier 1(핵심 30%: 12요소 완전 분해)과 Tier 2(배경 70%: 로컬 LLM 고속 요약) 2단계 지능형 독해 및 통합 매트릭스를 자동 생성합니다.
- **실행 명령어**:
  ```powershell
  python -m apps.cli.main run-batch-pipeline --topic "sensor degradation, UAV navigation" --data "IMU telemetry" --count 10
  ```
- **주요 산출물**:
  - `data/batch_runs/batch_run_<id>.json`
  - `data/batch_runs/<id>_summary.md`
  - `data/raw/pdfs/*.pdf` (다운로드된 PDF 캐시)
- **확인 방법**:
  ```powershell
  Get-ChildItem data/batch_runs/
  Get-Content (Get-ChildItem data/batch_runs/*_summary.md | Select-Object -Last 1).FullName
  ```

---

## 9단계 : 8대 표준 에이전트 도구 & MCP 생태계 (Agent Tools & MCP)
- **담당 모듈**: `packages/tools/`
- **역할 및 기능**: `search_paper`, `read_paper`, `search_github`, `read_repository`, `search_memory`, `save_memory`, `run_python`, `run_experiment`의 8대 표준 도구를 Model Context Protocol (MCP) 규격으로 에이전트에게 제공합니다.
- **실행 명령어**:
  ```powershell
  # 등록된 도구 목록 확인
  python -m apps.cli.main list-tools

  # 도구 직접 실행 테스트 (예: search_paper)
  python -m apps.cli.main run-tool search_paper '{"query": "sensor degradation", "limit": 3}'
  ```
- **주요 산출물**: 도구 실행 결과 JSON, `logs/llm_calls.log`
- **확인 방법**:
  ```powershell
  Get-Content logs/llm_calls.log -Tail 20
  ```

---

## 10단계 : 인터랙티브 AI 연구 대시보드 (Research Web Dashboard)
- **담당 모듈**: `apps/dashboard/`
- **역할 및 기능**: FastAPI 백엔드 및 모던 웹 인터페이스를 가동하여 Research Overview, Paper Explorer, D3.js 기반 대화형 지식/인용 그래프, 실시간 실험 벤치마크를 웹 브라우저에서 시각화합니다.
- **실행 명령어**:
  ```powershell
  python -m apps.cli.main run-dashboard --port 8000
  ```
- **주요 산출물**: 웹 서비스 인터페이스 (`http://localhost:8000`)
- **확인 방법**: 브라우저에서 `http://localhost:8000` 접속

---

## 11단계 : Research-to-Code 파이프라인 & 텔레메트리 전처리 (Code & Telemetry)
- **담당 모듈**: `packages/research_to_code/`, `packages/telemetry/`
- **역할 및 기능**:
  1. 원천 비행 컨트롤러 로그(`Holybro Pixhawk.zip`)를 정규화하여 물리 결함(Bias Drift, Hard Fault 등) 주입 벤치마크 데이터셋 생성.
  2. 선행 논문의 오픈소스 레포를 분석하여 재현 가능한 Conda/Docker 환경 및 엔드포인트 코드 자동 생성.
- **실행 명령어**:
  ```powershell
  # 텔레메트리 정규화 및 결함 주입
  python -m apps.cli.main ingest-telemetry --zip "Holybro Pixhawk.zip"
  python -m apps.cli.main inject-degradation --dataset holybro_pixhawk_flight_01

  # Research-to-Code 재현 환경 생성
  python -m apps.cli.main research-to-code pap_s2_073236e43aa0f404b1f2431a41600c947bc32e1f --output-dir data/reproduction/pap_073236
  ```
- **주요 산출물**:
  - `data/datasets/*.parquet` (정규화 및 결함 주입 텔레메트리 벤치마크)
  - `data/reproduction/<paper_id>/Dockerfile`, `environment.yml`, `reproduction_blueprint.md`
- **확인 방법**:
  ```powershell
  Get-ChildItem data/datasets/
  Get-ChildItem data/reproduction/
  ```

---

## 12단계 : Autonomous Experiment Agent (PyTorch 실험 & 벤치마크)
- **담당 모듈**: `packages/experimentation/`
- **역할 및 기능**: 수립된 1위 연구 가설을 검증하기 위해 PyTorch 멀티 모델 학습 루프를 자동 설계 및 가동하고, 결함 벤치마크 데이터셋에서 SOTA 대비 **54.9% 오차 감소** 성능 지표를 도출합니다.
- **실행 명령어**:
  ```powershell
  # 실험 파이프라인 가동
  python -m apps.cli.main run-experiment-pipeline --dataset holybro_pixhawk_flight_01_degraded_benchmark

  # 실험 레지스트리 및 리더보드 확인
  python -m apps.cli.main list-experiments
  ```
- **주요 산출물**: `data/experiments/*.pt` (가중치 파일), `experiments_registry.json`, 벤치마크 리포트
- **확인 방법**:
  ```powershell
  python -m apps.cli.main list-experiments
  Get-ChildItem data/experiments/
  ```

---

## 13단계 : Reviewer & Verification Agent (무결성 및 IEEE 동료평가)
- **담당 모듈**: `packages/verification/`
- **역할 및 기능**:
  1. 논문 주장의 1:1 원문 페이지 앵커링 무결성 검증.
  2. 생성된 코드의 4단계(Syntax, Import, Execution, Output) 무결성 검증.
  3. 실험 결과의 통계적 유의성($p < 0.01$) 검증.
  4. IEEE Transactions 심사위원 기준 종합 동료평가(Peer Review)를 수행하여 `STRONG_ACCEPT` 판정 도출.
- **실행 명령어**:
  ```powershell
  python -m apps.cli.main verify-paper-claims pap_s2_073236e43aa0f404b1f2431a41600c947bc32e1f
  python -m apps.cli.main verify-code --path packages/telemetry
  python -m apps.cli.main verify-research --plan plan_399d530864
  python -m apps.cli.main run-peer-review --plan plan_399d530864
  ```
- **주요 산출물**: `data/verification/peer_review_*.md`, `verification_report_*.md`
- **확인 방법**:
  ```powershell
  Get-ChildItem data/verification/
  Get-Content (Get-ChildItem data/verification/peer_review_*.md | Select-Object -Last 1).FullName
  ```

---

## 14단계 : IEEE Paper Synthesis Engine (학술 논문 자동 생성)
- **담당 모듈**: `packages/paper_writer/`
- **역할 및 기능**: 1위 연구 제안서, 관련 연구 188편, Pixhawk 실증 결함 벤치마크, PyTorch 54.9% 오차 감소 수치 및 통계 검증 결과를 바탕으로 IEEE Transactions 출판용 표준 6대 섹션 학술 논문 및 BibTeX 인용 파일을 자동 생성합니다.
- **실행 명령어**:
  ```powershell
  python -m apps.cli.main generate-paper --journal "IEEE Transactions on Aerospace and Electronic Systems (T-AES)"
  ```
- **주요 산출물**:
  - `data/papers/paper_*.md` (IEEE 표준 정식 학술 논문)
  - `data/papers/references_*.bib` (BibTeX 서지 정보)
- **확인 방법**:
  ```powershell
  Get-ChildItem data/papers/
  Get-Content (Get-ChildItem data/papers/*.md | Select-Object -Last 1).FullName
  ```

---

## 15단계 : 국민대학교 도서관 프록시 & Full-Text PDF 다운로더
- **담당 모듈**: `packages/ingestion/library_downloader/`
- **역할 및 기능**: 대학 도서관 프록시 세션 쿠키를 등록하여 IEEE Xplore, ScienceDirect, Springer 등 유료 페이월 논문의 실제 100% 원문 풀 텍스트 PDF를 자동 다운로드하고, 최신 원문 기준으로 지식베이스를 전면 재구축합니다.
- **실행 명령어**:
  ```powershell
  # 1. 도서관 쿠키 1회 등록
  python -m apps.cli.main set-library-cookie "복사한_도서관_쿠키문자열"

  # 2. 유료 논문 실제 Full-Text PDF 일괄 다운로드
  python -m apps.cli.main redownload-missing-pdfs --max-papers 50

  # 3. 최신 원문 PDF 기준 RAG & 지식 그래프 전면 재구축
  python -m apps.cli.main rebuild-knowledge-base
  ```
- **주요 산출물**:
  - `data/library_cookie.txt` (프록시 인증 쿠키)
  - `data/raw/pdfs/*.pdf` (100% 원문 풀 텍스트 PDF)
- **확인 방법**:
  ```powershell
  Get-ChildItem data/raw/pdfs/
  ```

---

## [마스터 단일 명령어] 전체 15단계 전자동 원클릭 완주

```powershell
python -m apps.cli.main run-autonomous-research-os `
    --topic "sensor degradation, UAV navigation, multimodal sensor fusion" `
    --data "Fixed-wing UAV multimodal flight telemetry dataset" `
    --use-existing-memory
```
