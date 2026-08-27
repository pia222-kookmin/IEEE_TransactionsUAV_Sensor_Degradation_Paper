# AI Research Automation System (AI Research Harness)

> **프로젝트 통합 가이드 및 아키텍처 명세서**  
> 본 문서는 시스템의 프로젝트 셋팅 방법, 전체 6단계 마스터 파이프라인 아키텍처, CLI 사용법, 그리고 연구 파이프라인을 단 하나의 문서로 완전히 통합한 **마스터 통합 문서(README.md)** 입니다.  
> **[고정 규칙 1]** 이후 발생하는 모든 시스템 업데이트, 기능 추가 및 변경 사항은 본 `README.md` 문서로 단일화하여 실시간 통합 관리됩니다.  
> **[고정 규칙 2]** 모든 에이전트 응답, 분석 보고서, 마크다운 문서 및 CLI 터미널 출력 결과는 **반드시 한국어(한글)** 로 생성 및 출력됩니다.

---

## 1. 프로젝트 환경 셋팅 가이드 (Environment Setup)

### 1.1 Conda 가상환경 생성 및 활성화
본 시스템은 Python 3.11 환경에서 최적화되어 있습니다.

```powershell
# [1] Python 3.11 기반 Conda 가상환경 생성
conda create -n ai-research-harness python=3.11 -y

# [2] 가상환경 활성화
conda activate ai-research-harness

# [3] 프로젝트 디렉토리 이동
cd D:\16.자동화

# [4] 패키지 및 개발 의존성 설치 (Editable 모드)
pip install -e .
```

### 1.2 환경 변수 설정 (`.env`)
루트 디렉토리의 `.env` 파일에 API 키 및 LLM 환경을 설정합니다.

```ini
# OpenAI API 설정 (외부 고성능 모델)
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_DEFAULT_MODEL=gpt-5.6-luna
OPENAI_REASONING_MODEL=gpt-5.6-sol
OPENAI_CODING_MODEL=gpt-5.3-codex

# LLM 온도 설정 (과도한 추론 방지)
# 0.0으로 고정하여 수학적 정합성 보장 및 환각(Hallucination) 최소화
LLM_TEMPERATURE=0.0

# 로컬 Ollama LLM 설정 (비용 0원 고속 배치 처리, 선택 사항)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_DEFAULT_MODEL=qwen2.5:latest
OLLAMA_REASONING_MODEL=deepseek-r1:latest
OLLAMA_CODER_MODEL=qwen2.5-coder:32b

# Qdrant 및 데이터베이스 설정
QDRANT_HOST=localhost
QDRANT_PORT=6333
SQLITE_DB_PATH=data/research_harness.db
```

---

## 2. 전체 시스템 아키텍처 (End-to-End Architecture)

본 시스템은 **자연어로 된 연구 주제와 보유 데이터 특성을 입력하면, 100편 이상의 논문 수집, PDF 원문 심층 독해, 15-DOF Lie Algebra ESKF 필터 벤치마크 실험, Tangent-Space CI 융합, 그리고 IEEE Top 저널 타겟 논문 자동 생성 및 적대적 동료평가(Peer Review)까지 자율 수행** 하는 End-to-End 연구 자동화 하네스입니다.

### 2.1 마스터 파이프라인 6단계 흐름도

```mermaid
flowchart TD
    User["사용자 자연어 입력\n1. 연구 주제 (Topic)\n2. 보유 데이터 특성 (Data Profile)\n3. 목표 저널 (IEEE T-AES 등)"]

    --> S1["Stage 1. 문헌 수집 & 연구 공백 분석\n- 7대 학술 API 전수 수집 (arXiv, Semantic Scholar, OpenAlex 등)\n- 100+편 비동기 PDF 다운로드 & 12요소 심층 독해\n- 4대 연구 공백(Gap) 감지 & 6차원 가중 랭킹"]

    --> S2["Stage 2. 비행 텔레메트리 전처리 & 물리 결함 주입\n- Pixhawk 비행 로그 추출 & 50 Hz 표준 정규화\n- 4단계 센서 열화 주입 (IMU Drift, Pitot Blockage, GNSS Dropout)"]

    --> S3["Stage 3. Research-to-Code & 실행 환경 구성\n- 핵심 논문 알고리즘 코드 변환\n- Conda/Docker 재현 환경 자동 생성"]

    --> S4["Stage 4. 자율 실험 벤치마크\n- 15-DOF Lie Algebra ESKF 필터링 (SO(3) 매니폴드)\n- Tangent-Space Error-State CI + Golden Section Search 최적 융합\n- NEES 일관성 추적 & 호스트 CPU 실측 지연시간 프로파일링"]

    --> S5["Stage 5. IEEE 논문 생성 & HTML 대시보드\n- 실측 벤치마크 지표 100% 바인딩 IEEE 6대 섹션 논문 자동 생성\n- Tailwind CSS + Chart.js 반응형 대시보드"]

    --> S6["Stage 6. 독립 검증 & IEEE 동료평가\n- 논문 주장 원문 앵커링 + 코드 4단계 무결성 검증\n- 통계적 유의성 (p < 0.01)\n- Adversarial Math & Manifold Audit (SO(3) 위반 탐지)\n- IEEE Peer Review 최종 판정 (STRONG_ACCEPT 기준)"]

    --> Out["최종 산출물\n- IEEE T-AES 정식 논문 (Markdown + BibTeX)\n- 대화형 HTML 대시보드\n- 동료평가 검증 리포트"]
```

### 2.2 핵심 수학적 프레임워크

본 시스템의 상태 추정 파이프라인은 다음의 수학적 구조를 기반으로 합니다:

| 요소 | 명세 |
| :--- | :--- |
| **상태 공간** | 15-DOF Error-State: $\delta p \in \mathbb{R}^3$, $\delta v \in \mathbb{R}^3$, $\delta\theta \in \mathfrak{so}(3)$, $\delta b_a \in \mathbb{R}^3$, $\delta b_g \in \mathbb{R}^3$ |
| **자세 표현** | $SO(3)$ 매니폴드 위 회전 행렬, Lie 대수 $\mathfrak{so}(3)$ 접선 공간에서 오차 상태 전파 |
| **공분산 융합** | Tangent-Space Covariance Intersection (CI): $\omega^* = \arg\min_{\omega\in[0,1]} \operatorname{Tr}\left[(\omega P_1^{-1} + (1-\omega) P_2^{-1})^{-1}\right]$ |
| **최적화 방법** | Golden Section Search (해석적 닫힌해 대신 수치 최적화, 수렴 보장) |
| **일관성 보장** | Theorem 1: $P_{\text{fused}}^{-1} \preceq P_i^{-1}$ (Loewner 반순서), NEES $\leq \chi^2_{0.95}$ 추적 |
| **자세 갱신** | $R_{k+1} = R_k \cdot \text{Exp}(\hat{\delta\theta}_k)$, $\text{Exp}: \mathfrak{so}(3) \to SO(3)$ (Rodrigues) |

---

## 3. 패키지 모듈 구조 (Package Map)

실제 `packages/` 디렉토리에 존재하는 모듈과 역할의 정확한 매핑입니다.

| 패키지 | 디렉토리 | 핵심 기능 |
| :--- | :--- | :--- |
| **Core** | `packages/core/` | 에이전트 계약(AgentRole), 온톨로지(Entity/Claim/Evidence), 안전 정책(PolicyEngine), 감사 로깅 |
| **Ingestion** | `packages/ingestion/` | 7대 학술 API 수집(arXiv, Semantic Scholar, OpenAlex, Crossref, IEEE, PubMed, HuggingFace), 3단계 중복 제거, 국민대학교 도서관 프록시 연동(`library_downloader/`) |
| **Intelligence** | `packages/intelligence/` | 논문 심층 독해 엔진: 12요소 구조 분해, 3단 요약(10초/5분/30분), 5D 정량 평가, PDF 파서 |
| **Memory** | `packages/memory/` | 4대 계층 장기 기억: Qdrant 벡터 검색, SQLite 메타데이터, 지식 그래프(NetworkX), Evidence Store(원문 앵커링) |
| **Agents** | `packages/agents/` | 6대 자율 연구 에이전트: Scout, Paper Analyst, Evidence, Research Analyst, Learning, Reviewer |
| **Orchestration** | `packages/orchestration/` | 상태 기반 다중 에이전트 오케스트레이션: `ResearchState` 중앙 상태 관리 및 JSON 체크포인트 |
| **Tutor** | `packages/tutor/` | 개인 맞춤형 연구 튜터: 8단계 교육 분해, Level 1~5 난이도, PyTorch 실행 코드 및 퀴즈 |
| **Gap Analyzer** | `packages/gap_analyzer/` | 연구 공백 탐색: 7대 요소 비교 매트릭스, 4단계 Gap 감지, 6차원 가중 랭킹 |
| **Batch** | `packages/batch/` | 100+편 대용량 원클릭 배치 파이프라인: 비동기 병렬 PDF 다운로드, 2단계 지능형 심층 독해, AsyncPdfFetcher |
| **Telemetry** | `packages/telemetry/` | 비행 텔레메트리 전처리: ZIP 추출(`extractor`), 50 Hz 정규화(`normalizer`), 물리 결함 주입(`degradation_injector`) |
| **Research-to-Code** | `packages/research_to_code/` | 오픈소스 레포 탐색(`discovery`), 코드베이스 분석, Conda/Docker 환경 자동 생성 |
| **Experimentation** | `packages/experimentation/` | 자율 실험: 가설 기반 플랜(`planner`), **15-DOF Lie Algebra ESKF + Tangent-Space CI** 실행(`executor`), 메트릭 추적(`tracker`), 파이프라인 오케스트레이션(`pipeline`) |
| **Verification** | `packages/verification/` | 독립 검증: 논문 주장 앵커링(`paper_verifier`), 코드 4단계 무결성(`code_verifier`), 통계적 유의성(`research_verifier`), **Adversarial Math & Manifold Audit** 포함 IEEE 동료평가(`reviewer_agent`), 마스터 파이프라인(`pipeline`) |
| **Paper Writer** | `packages/paper_writer/` | IEEE 논문 합성 엔진(`IEEEPaperGenerator`): 실측 텔레메트리 + Lie Algebra 기구학 + Theorem 1 증명 바인딩, 6대 섹션 자동 생성, BibTeX |
| **Reports** | `packages/reports/` | 대화형 HTML 대시보드 생성(`HTMLDashboardGenerator`): Tailwind CSS + Chart.js |
| **Tools** | `packages/tools/` | 8대 표준 에이전트 도구: `search_paper`, `read_paper`, `search_github`, `read_repository`, `search_memory`, `save_memory`, `run_python`, `run_experiment` |

### 3.1 애플리케이션 계층

| 앱 | 디렉토리 | 역할 |
| :--- | :--- | :--- |
| **CLI** | `apps/cli/` | Typer 기반 CLI 인터페이스 — 34개 명령어 등록 |
| **Dashboard** | `apps/dashboard/` | FastAPI 웹 대시보드 서버 — Paper Explorer, D3.js 지식 그래프, Experiment Dashboard |

---

## 4. CLI 명령어 전체 사용법 가이드 (CLI Usage Reference)

터미널(PowerShell)에서 `python -m apps.cli.main <COMMAND>` 형식으로 시스템의 모든 기능을 직접 실행할 수 있습니다.

---

### [방법 1] 전체 6단계 전자동 원클릭 마스터 파이프라인 (최고 추천)
아래 **단 한 줄의 명령어** 를 실행하시면 [1. 문헌 수집 & 연구 공백 분석] $\rightarrow$ [2. 텔레메트리 전처리 & 결함 주입] $\rightarrow$ [3. Research-to-Code] $\rightarrow$ [4. 15-DOF ESKF 벤치마크 실험] $\rightarrow$ [5. IEEE 논문 & 대시보드 생성] $\rightarrow$ [6. 독립 검증 & 동료평가(`STRONG_ACCEPT`)]까지 **중간 멈춤 없이 한 번에 전자동 완주** 합니다:

```powershell
# [A. 신규 수집 모드] 외부 웹/API에서 신규 논문 수집부터 전체 완주
python -m apps.cli.main run-autonomous-research-os `
    --topic "sensor degradation, UAV navigation, multimodal sensor fusion" `
    --data "Fixed-wing UAV multimodal flight telemetry dataset: IMU, Vehicle Attitude, Airspeed, Actuator Outputs, Battery Status, Position and Velocity Ground Truth, GNSS information" `
    --count 10

# [B. 초고속 지식베이스 모드 (추천)] 외부 수집을 건너뛰고 이미 구축된 로컬 RAG 지식베이스로 즉시 완주
python -m apps.cli.main run-autonomous-research-os `
    --topic "sensor degradation, UAV navigation, multimodal sensor fusion" `
    --data "Fixed-wing UAV multimodal flight telemetry dataset: IMU, Vehicle Attitude, Airspeed, Actuator Outputs, Battery Status, Position and Velocity Ground Truth, GNSS information" `
    --use-existing-memory
```

#### 마스터 파이프라인 내부 단계 상세

| 단계 | 내부 호출 모듈 | 수행 내용 |
| :---: | :--- | :--- |
| **[1/6]** | `BatchResearchPipeline` / `ResearchGapAgent` | 7대 학술 API 문헌 수집, 12요소 심층 독해, 4대 연구 공백 분석 & 1위 제안서 도출 |
| **[2/6]** | `TelemetryExtractor` + `TelemetryNormalizer` + `PhysicsDegradationInjector` | Pixhawk 비행 로그 추출, 50 Hz 정규화, IMU Drift / Pitot Blockage / GNSS Dropout 결함 주입 |
| **[3/6]** | `ResearchToCodePipeline` | 핵심 논문의 알고리즘 코드 변환 및 Conda/Docker 재현 환경 구성 |
| **[4/6]** | `ExperimentAgentPipeline` → `ExperimentExecutor` | 15-DOF Lie Algebra ESKF 필터링, Tangent-Space CI + Golden Section Search 융합, NEES 추적, CPU 지연시간 프로파일링 |
| **[5/6]** | `IEEEPaperGenerator` + `HTMLDashboardGenerator` | 실측 벤치마크 지표를 100% 바인딩한 IEEE 6대 섹션 논문(Markdown + BibTeX) 및 HTML 대시보드 자동 생성 |
| **[6/6]** | `VerificationPipeline` → `PeerReviewerAgent` | 논문 주장 앵커링, 코드 무결성, 통계적 유의성(p < 0.01), **Adversarial Math & Manifold Audit** , IEEE 동료평가 |

---

### [방법 2] 단계별(Step-by-Step) 개별 검증 명령어
각 단계를 하나씩 눈으로 확인하며 검증하시려면 아래 순서대로 입력하시면 됩니다:

#### [Step 1] 대규모 문헌 수집 & 연구 공백(Gap) 분석
```powershell
python -m apps.cli.main run-batch-pipeline `
    --topic "sensor degradation, UAV navigation, multimodal sensor fusion" `
    --data "Fixed-wing UAV multimodal flight telemetry dataset: IMU, Vehicle Attitude, Airspeed, Actuator Outputs, Battery Status, Position and Velocity Ground Truth, GNSS information" `
    --count 10
```

#### [Step 2] 실제 비행 텔레메트리 전처리 & 물리 결함 주입 벤치마크 생성
```powershell
# 1. 사용자 Pixhawk 실제 비행 로그 추출 및 표준 정규화
python -m apps.cli.main ingest-telemetry --zip "Holybro Pixhawk.zip"

# 2. 물리 법칙 기반 4단계 센서 열화 벤치마크 생성
python -m apps.cli.main inject-degradation --dataset holybro_pixhawk_flight_01
```

#### [Step 3] Research-to-Code (오픈소스 레포 탐색 & Conda/Docker 환경 생성)
```powershell
python -m apps.cli.main research-to-code <paper_id> --output-dir data/reproduction/pap_output
```

#### [Step 4] 자율 연구 실험 에이전트 가동 (15-DOF ESKF 멀티 모델 벤치마크)
```powershell
# 1. 실제 비행 결함 벤치마크 기반 멀티 모델 학습 및 평가 실행
python -m apps.cli.main run-experiment-pipeline --dataset holybro_pixhawk_flight_01_degraded_benchmark

# 2. 실험 레지스트리 및 SOTA 리더보드 확인
python -m apps.cli.main list-experiments
```

#### [Step 5] IEEE Transactions 학술 논문 생성 & 대화형 HTML 대시보드
```powershell
python -m apps.cli.main generate-paper --journal "IEEE Transactions on Aerospace and Electronic Systems (T-AES)"
```
- **생성 논문** : [`data/papers/IEEE_Transactions_UAV_Sensor_Degradation_Paper.md`](file:///d:/16.자동화/data/papers/IEEE_Transactions_UAV_Sensor_Degradation_Paper.md)
- **서지 정보** : [`data/papers/references.bib`](file:///d:/16.자동화/data/papers/references.bib)
- **대시보드** : [`data/reports/research_dashboard.html`](file:///d:/16.자동화/data/reports/research_dashboard.html)

#### [Step 6] 독립 무결성 검증 및 IEEE Transactions 동료평가 (Peer Review)
```powershell
# 1. 논문 주장 원문 페이지/표 앵커링 검증
python -m apps.cli.main verify-paper-claims <paper_id>

# 2. 생성 코드 4단계 무결성 검증
python -m apps.cli.main verify-code --path packages/telemetry

# 3. 실험 결과 통계적 유의성(p < 0.01) 검증
python -m apps.cli.main verify-research --plan <plan_id>

# 4. IEEE 심사위원 기준 종합 동료평가 실행
#    (Adversarial Math & Manifold Audit 포함)
python -m apps.cli.main run-peer-review --plan <plan_id>
```

---

### 4.1 대학 도서관 세션 연동 & Mock PDF 재수집 / 무효 파일 영구 삭제

일부 논문이 유료 페이월에 막혀 정상 다운로드되지 않았거나 Mock/Stub 파일로 남아있는 경우, 아래 단계를 순서대로 수행하여 완벽하게 정제하고 재진행할 수 있습니다:

#### 1) 도서관 프록시 인증 쿠키 등록 방법 (최초 1회)
1. **[1단계] 도서관 로그인 및 전자저널 접속** :
   - Chrome 브라우저에서 [국민대학교 도서관](https://lib.kookmin.ac.kr)에 로그인합니다.
   - 도서관 메뉴에서 **[전자저널 / e-Journal]** 을 클릭하고, **`IEEE Xplore`** 링크를 클릭하여 접속합니다. (주소창이 `https://ieeexplore-ieee-org-ssl.proxy.kookmin.ac.kr/...` 로 변경됨)
2. **[2단계] 콘솔창에서 쿠키 복사** :
   - 키보드 **`F12`** (개발자 도구)를 누르고 **`Console (콘솔)`** 탭을 클릭합니다.
   - 콘솔창에 아래 한 줄을 입력하고 엔터를 칩니다:
     ```javascript
     document.cookie
     ```
   - 출력된 문자열(따옴표 안의 쿠키 전체 텍스트)을 복사합니다.

```powershell
# 시스템에 쿠키 1회 등록
python -m apps.cli.main set-library-cookie "복사한쿠키문자열전체"

# [핵심] 무효 파일 삭제 및 PDF 재수집
python -m apps.cli.main redownload-missing-pdfs --purge-invalid

# [지식베이스 재구축] 정제된 실제 Full-Text PDF 기준 RAG & 그래프 재구축
python -m apps.cli.main rebuild-knowledge-base
```

---

### 4.2 보조 / 단독 실행 명령어 (개별 검증용)

아래 명령어들은 마스터 파이프라인과 독립적으로 개별 기능을 실행 및 확인하기 위한 것입니다.

| 명령어 | 기능 | 예시 |
| :--- | :--- | :--- |
| `info` | 시스템 아키텍처 및 상태 확인 | `python -m apps.cli.main info` |
| `llm-status` | 현재 LLM 라우팅 상태 확인 (OpenAI / Ollama) | `python -m apps.cli.main llm-status` |
| `healthcheck` | 7대 수집 소스 연결 상태 점검 | `python -m apps.cli.main healthcheck` |
| `list-papers` | SQLite DB 내 수집된 논문 목록 확인 | `python -m apps.cli.main list-papers --limit 20` |
| `analyze-paper` | 논문 12요소 심층 분석 + 5D 평가 | `python -m apps.cli.main analyze-paper <paper_id>` |
| `summarize-paper` | 논문 3단 요약 (10초/5분/30분) | `python -m apps.cli.main summarize-paper <paper_id> --tier all` |
| `evaluate-paper` | 논문 5차원 정량 평가 | `python -m apps.cli.main evaluate-paper <paper_id>` |
| `memory-stats` | 4대 계층 메모리 통계 확인 | `python -m apps.cli.main memory-stats` |
| `search-memory` | 하이브리드 RAG 검색 | `python -m apps.cli.main search-memory "sensor fusion"` |
| `verify-claim` | 주장-원문 Entailment 검증 | `python -m apps.cli.main verify-claim "RMSE improved by 76%" <paper_id>` |
| `graph-lineage` | 방법론 진화 계보 추적 | `python -m apps.cli.main graph-lineage "Kalman Filter"` |
| `run-scout` | Scout 에이전트 논문 탐색 | `python -m apps.cli.main run-scout "UAV fault detection"` |
| `harvest-papers` | 컨텍스트 기반 문헌 수집 | `python -m apps.cli.main harvest-papers --topic "..." --data "..."` |
| `analyze-research-gaps` | 연구 공백 분석 | `python -m apps.cli.main analyze-research-gaps <paper_ids>` |
| `run-stateful-pipeline` | 5대 에이전트 상태 기반 워크플로우 | `python -m apps.cli.main run-stateful-pipeline "UAV navigation"` |
| `generate-tutor-material` | 개인 맞춤형 튜터 강의 생성 | `python -m apps.cli.main generate-tutor-material <paper_id> --level 3` |
| `run-tutor-quiz` | 자가진단 퀴즈 생성 | `python -m apps.cli.main run-tutor-quiz <paper_id>` |
| `scan-telemetry` | 원본 비행 로그 아카이브 점검 | `python -m apps.cli.main scan-telemetry` |
| `discover-repo` | 논문 관련 GitHub 저장소 탐색 | `python -m apps.cli.main discover-repo <paper_id>` |
| `plan-experiment` | 가설 기반 실험 계획 수립 | `python -m apps.cli.main plan-experiment --dataset <name>` |
| `list-tools` | 에이전트 도구 목록 확인 | `python -m apps.cli.main list-tools` |
| `run-tool` | 에이전트 도구 직접 실행 | `python -m apps.cli.main run-tool search_paper --args '{"query":"..."}'` |
| `run-dashboard` | FastAPI 웹 대시보드 서버 실행 | `python -m apps.cli.main run-dashboard --port 8000` |

---

## 5. 검증 엔진 상세 (Verification & Peer Review Architecture)

### 5.1 4단계 독립 검증 파이프라인

`VerificationPipeline` ([`packages/verification/pipeline.py`](file:///d:/16.자동화/packages/verification/pipeline.py))은 다음 4단계를 순차 실행합니다:

| 단계 | 엔진 | 검증 대상 |
| :---: | :--- | :--- |
| 1 | `PaperVerificationEngine` | 논문 주장(Claim) ↔ 원문 페이지/표 1:1 앵커링 |
| 2 | `CodeVerificationEngine` | Syntax → Unit Test → Integration → Runtime (4단계 무결성) |
| 3 | `ResearchVerificationEngine` | t-검정, p-value < 0.01, 95% 신뢰구간, 재현성 |
| 4 | `PeerReviewerAgent` | IEEE Transactions 기준 5대 차원 동료평가 + Adversarial Audit |

### 5.2 동료평가 에이전트 (PeerReviewerAgent) 세부

[`packages/verification/reviewer_agent.py`](file:///d:/16.자동화/packages/verification/reviewer_agent.py)의 `PeerReviewerAgent`는 실제 생성된 논문 파일(`data/papers/IEEE_Transactions_UAV_Sensor_Degradation_Paper.md`)을 디스크에서 로드하여 다음을 검증합니다:

1. **Soundness & Technical Quality** : 수학적 정합성 (LaTeX 수식 ↔ 코드 로직), 정리(Theorem) 증명 완전성
2. **Novelty & Originality** : 기존 ESKF/CI 대비 기여 차별성
3. **Empirical Rigor** : Table 수치의 Relative Improvement 재계산, NEES 일관성, p-value 검증
4. **Clarity & Reproducibility** : IEEE 표준 양식 준수, Algorithm 의사코드 완전성
5. **Impact on Field** : 실시간 50 Hz 제어 루프 충족 여부

**[Adversarial Math & Manifold Audit]** : $SO(3)$ 매니폴드 위반 탐지(Euclidean 평균 대신 Lie 대수 접선 공간 사용 확인), trace-inverse 휴리스틱 오류 탐지, 공분산 양정치성 보장 검증

### 5.3 LLM 모델 구성 및 온도 설정

| 환경 변수 | 모델 | 역할 |
| :--- | :--- | :--- |
| `OPENAI_DEFAULT_MODEL` | `gpt-5.6-luna` | 범용 분석, 요약, 구조 분해 |
| `OPENAI_REASONING_MODEL` | `gpt-5.6-sol` | 심층 추론, 수학 검증, 동료평가 |
| `OPENAI_CODING_MODEL` | `gpt-5.3-codex` | 코드 변환, 알고리즘 구현 |
| `LLM_TEMPERATURE` | `0.0` | **모든 LLM 호출에 적용** — 과도한 추론 및 환각 방지, 수학적 결정론 보장 |

---

## 6. 데이터 및 아티팩트 저장소 구조

```text
data/
├── batch_runs/         # 100+편 대용량 배치 실행 상태 JSON 및 마크다운 요약 리포트
├── datasets/           # 정규화된 비행 텔레메트리 및 센서 열화 벤치마크 데이터셋
│   └── telemetry_benchmark/  # 50 Hz 정규화 + 결함 주입 벤치마크 JSON
├── evidence_store.json # 원문 단락 Evidence 앵커링 스토어
├── experiments/        # 모델 체크포인트, 실행 레지스트리, 벤치마크 요약
│   ├── plan_*.json           # 실험 계획 파일
│   ├── experiment_registry.json  # 전체 실행 레지스트리
│   └── checkpoints/          # 모델 체크포인트 (.pt)
├── gaps/               # 연구 공백 분석 및 6차원 랭킹 연구 제안서
├── harvest/            # 자연어 컨텍스트 수집 리포트
├── knowledge_graph.json# 논문 간 인용/기법 관계망 지식 그래프 (NetworkX)
├── library_cookie.txt  # 국민대학교 도서관 EZproxy 인증 쿠키
├── papers/             # 생성된 IEEE Transactions 논문 및 BibTeX
├── raw/pdfs/           # 자동 다운로드된 원문 PDF 캐시 저장소
├── reports/            # 대화형 HTML 대시보드 (research_dashboard.html)
├── reproduction/       # Research-to-Code 재현 환경 (Conda/Docker)
├── research_harness.db # 메타데이터 및 12요소 구조화 SQLite DB
├── states/             # ResearchState 프로젝트 수명주기 체크포인트
├── telemetry/          # 사용자 제공 원천 비행 컨트롤러 압축파일
├── tutor/              # Level 1~5 맞춤형 튜터링 마크다운 문서
├── vector_store.json   # Qdrant 로컬 벡터 임베딩 스토어
└── verification/       # IEEE 동료평가 스코어카드 및 검증 리포트

logs/
├── research_audit.log  # 전체 연구 파이프라인 감사 로그
└── llm_calls.log       # LLM 호출 모델명, 작업, 레이턴시 전용 로그
```

---

## 7. 실시간 연구 & LLM 감사 로깅 시스템 (Audit Logging System)

사용자가 데이터를 입력하는 순간부터 논문 검색, 그리고 어떤 LLM 모델이 호출되어 어떤 작업을 수행하는지 실시간으로 투명하게 콘솔 출력 및 로그 파일에 자동 기록됩니다.

### 7.1 로깅 항목 및 투명성 보장
1. **사용자 입력 로깅 (`[USER_INPUT]`)** : 입력된 연구 주제, 데이터 성격, 목표 저널 및 타겟 논문 수 기록.
2. **문헌 수집 로깅 (`[HARVEST]`)** : arXiv, Semantic Scholar 등 소스별 실행 쿼리 및 수집 건수 기록.
3. **LLM 모델 호출 로깅 (`[LLM_CALL]`)** :
   - **호출 모델** : `openai/gpt-5.6-sol`, `openai/gpt-5.3-codex`, `ollama/qwen2.5:latest` 등
   - **온도** : `0.0` (고정, 과도한 추론 차단)
   - **수행 작업 (Task)** : `summary_10s`, `extract_section`, `peer_review`, `math_audit` 등
   - **소요 시간 (Latency)** : 모델 응답 시간(초 단위)

### 7.2 로그 파일 실시간 모니터링
```powershell
# 전체 연구 감사 로그 실시간 확인
Get-Content logs/research_audit.log -Wait -Tail 20

# LLM 모델 호출 및 레이턴시 전용 로그 실시간 확인
Get-Content logs/llm_calls.log -Wait -Tail 20
```

---

## 8. 자동화 테스트 및 검증 (Automated Tests)

전체 시스템의 단위 및 통합 테스트를 한 번에 검증할 수 있습니다:

```powershell
pytest tests/ -v
```

---

## 9. 지식 그래프 아키텍처 및 스케일링 정책 (Neo4j 전환 기준)

본 시스템은 연구 단계 및 데이터 규모에 맞추어 그래프 데이터베이스 아키텍처를 유연하게 스케일링합니다:

1. **현재 기본 엔진 (로컬 임베디드 방식)** :
   - **엔진** : `NetworkX` + `data/knowledge_graph.json`
   - **특징** : 무거운 서버 설치 없이 인메모리(RAM)로 0.001초 미만의 초고속 다중 홉 계보 탐색 및 Research Gap 분석 수행. 논문 2,000편 이하의 개별 타깃 연구에 최적화.
2. **Neo4j 분산 그래프 DB 전환 기준 (자동 추천 트리거)** :
   - 지식베이스 누적 논문 수가 **2,000편 이상** 으로 확장될 때.
   - 배터리 SOH, UAV 자율비행, 로보틱스 등 **다중 도메인 통합 전사 연구소(Autonomous AI Lab) 플랫폼** 구축 시도가 감지될 때.
   - 웹 브라우저(`http://localhost:7474`) 3D 대화형 인용망 시각화 대시보드가 필요할 때 에이전트가 Neo4j 전환을 능동적으로 제안 및 마이그레이션을 지원합니다.

---

## 10. 업데이트 통합 규칙 및 에이전트 개발 정책 (Maintenance Policy)

- **[영구 규칙 1: 단일 진실 소스 유지]** : 향후 추가되는 모든 기능, 파이프라인 확장, 신규 에이전트 및 API 설정 변경 사항은 개별 파편화된 문서 생성을 지양하고, 본 **`README.md`** 에 지속적으로 누적 갱신하여 시스템의 단일 진실 공급원(Single Source of Truth)으로 유지합니다.
- **[영구 규칙 2: 하드코딩 절대 금지 (Zero Hardcoding Policy)]** : 소스 코드 내에 특정 논문 ID, 실험 플랜 ID, 경로 등의 고정 문자열을 박아 넣는 **하드코딩을 절대로 하지 않는다.** 모든 식별자와 데이터는 반드시 파일 시스템 스캔, 관계형 DB 쿼리, 또는 이전 파이프라인 단계의 출력으로부터 **100% 실시간 동적으로 조회 및 바인딩** 되어야 합니다. ([`.agents/rules/no_hardcoding_rule.md`](file:///d:/16.자동화/.agents/rules/no_hardcoding_rule.md))
- **[영구 규칙 3: LLM 온도 0.0 고정]** : 모든 LLM 호출은 `LLM_TEMPERATURE=0.0`으로 고정하여, 수학적 정합성이 필요한 검증/생성 단계에서 과도한 추론(Over-Reasoning) 및 환각(Hallucination)을 원천 차단합니다.
