# AI Research Agent Harness & Ontology System — Phase 0

## 1. 목표와 설계 원칙

이 시스템은 최신 AI 논문·기술·소스코드를 지속 수집하여, 근거가 추적되는 연구 지식으로 전환하고, 학습·구현·실험·검증을 거쳐 새로운 연구 가설로 되돌리는 연구 운영 시스템이다.

최종 산출물은 IEEE 최상위 저널 투고를 지원할 수준의 **재현성, 인용 근거, 실험 기록, 검증 가능성**을 갖춰야 한다. 시스템이 생성한 텍스트나 아이디어는 연구 결과가 아니라 후보이며, 사람의 연구 책임자 승인 없이는 논문 주장·외부 발송·비용 발생 작업을 확정하지 않는다.

설계 원칙:

- **Evidence-first**: 모든 요약, 비교, Gap, 코드 제안은 원문 위치·버전·수집 시각을 연결한다.
- **Human-gated autonomy**: 자동 수집/분류는 허용하되, 발송·실험 실행·연구 주장·투고용 문서는 승인 단계가 필요하다.
- **Reproducible by default**: 데이터셋, 프롬프트, 모델, 환경, 코드 커밋, seed, 결과를 실험 단위로 기록한다.
- **CPU/Windows first**: 초기 구현은 Windows + Conda + CPU에서 구동한다. GPU·클라우드·분산 큐는 인터페이스만 준비하고 나중에 추가한다.
- **Modular monolith first**: Phase 0~5는 하나의 Python 서비스/작업자 구조로 시작하고, 실제 병목이 확인될 때만 분리 서비스로 확장한다.
- **Ontology before RAG**: 벡터 검색만으로 연구 지식을 관리하지 않는다. 명시적인 엔터티·관계·근거 그래프를 기준으로 검색과 추론을 결합한다.

## 2. 시스템 경계

### 포함 범위

- 논문, 공식 블로그/문서, 코드 저장소, 벤치마크의 수집·정규화·중복 제거
- 문서 구조화, 요약, 비교, 인용 근거 추출, 지식 그래프화
- 연구 메모리/RAG, 학습자료·구현 가이드 생성
- 연구 Gap/가설, 코드 스캐폴드, 실험 계획/실행/검증
- n8n 기반 정기 실행, 대시보드, 이메일/가용 알림 채널 보고

### 제외 범위 (초기)

- 무인 논문 투고, 외부 계정에 대한 무제한 쓰기, 자동 비용 결제
- 저작권 원문을 장기 보관·재배포하는 기능 (메타데이터, 허용된 초록/링크 중심)
- 안전성 검토가 없는 외부 코드의 자동 실행

## 3. 논리 아키텍처

```mermaid
flowchart LR
  S[Sources\narXiv · Semantic Scholar · OpenAlex\nPapers with Code · GitHub · 공식 RSS] --> I[Ingestion Layer]
  I --> Q[Raw Store\n원본/메타데이터/수집 로그]
  I --> N[Normalization & Dedup]
  N --> P[Paper Intelligence\n구조화 · 요약 · 근거 추출 · 비교]
  P --> O[Research Ontology & Knowledge Graph]
  P --> V[Vector Index]
  O <--> R[Research Memory / RAG]
  V <--> R
  R --> A[Multi-Agent Research Core]
  A --> L[Learning / Implementation Material]
  A --> G[Gap & Hypothesis Candidates]
  G --> C[Research-to-Code\n승인된 계획만]
  C --> E[Experiment Harness\n격리 실행]
  E --> X[Reviewer / Verification]
  X --> O
  X --> D[Dashboard & Reports]
  D --> M[Email / Slack / Teams 등\n승인된 채널]
  W[n8n Scheduler & Approval Workflows] --> I
  W --> A
  W --> D
```

### 제어 평면과 데이터 평면

| 구분 | 책임 | 초기 구현 |
|---|---|---|
| 데이터 평면 | 수집, 저장, 분석, 검색, 실험 결과 생성 | Python workers + PostgreSQL/파일 저장소 |
| 제어 평면 | 스케줄, 큐, 재시도, 승인, 감사, 알림 | n8n + 작업 상태 DB |
| 검증 평면 | 근거 검사, 중복/오류/재현성 검사, 사람 검토 | 규칙 엔진 + reviewer agent + 승인 UI |

## 4. 권장 초기 기술 스택 (Windows + CPU)

| 영역 | Phase 0 권장안 | 선택 이유 |
|---|---|---|
| 언어/환경 | Python 3.11, Conda | AI/RAG/실험 생태계 및 Windows 호환성 |
| API/UI | FastAPI, 간단한 React 또는 Streamlit | API 우선, 빠른 연구용 대시보드 |
| 관계형 DB | PostgreSQL 16 + pgvector | 메타데이터·감사·벡터를 한 DB에서 시작 |
| 파일 저장 | 로컬 `data/` + 콘텐츠 해시 | 원본/파생물의 재현성과 중복 방지 |
| 그래프 | PostgreSQL 관계 테이블로 시작; 필요 시 Neo4j | 초기 운영 복잡도를 낮추고 그래프 질의 확장 여지 확보 |
| 작업 실행 | APScheduler/Celery 대체 경량 worker; n8n은 Phase 10 | CPU 단일 장비에서 단순하고 디버깅이 쉬움 |
| LLM 계층 | Provider adapter (OpenAI/로컬 모델) | 모델 교체, 비용·품질·보안 정책 분리 |
| 문서 파싱 | PyMuPDF/GROBID 옵션, HTML/RSS 파서 | PDF 구조와 웹 소스의 분리 처리 |
| 실험 | Conda 환경 고정 + pytest + MLflow(후속) | 실행 환경과 결과 추적 |
| 비밀 관리 | `.env` 미커밋 + Windows Credential Manager/Secret store | API 키가 코드/로그에 노출되지 않도록 함 |

PostgreSQL 설치가 어려운 초기 검증 단계에서는 SQLite를 임시로 쓸 수 있으나, 다중 작업자·벡터 검색·운영 감사가 필요해지는 Phase 3 이전에 PostgreSQL로 전환한다.

## 5. 연구 온톨로지 (최소 핵심 모델)

### 핵심 엔터티

| 엔터티 | 주요 속성 | 예시 관계 |
|---|---|---|
| `ResearchArtifact` | 유형, URL, DOI/arXiv ID, 버전, 라이선스, 해시 | `HAS_VERSION`, `CITES`, `IMPLEMENTS` |
| `Paper` | 제목, 초록, 발표일, 분야, venue, 저자 | `PROPOSES`, `EVALUATES_ON`, `REPORTS_METRIC` |
| `CodeRepository` | URL, commit SHA, 언어, 라이선스, 상태 | `IMPLEMENTS`, `REPRODUCES` |
| `Method` | 이름, 문제정의, 입력/출력, 가정 | `IMPROVES`, `COMPARED_WITH` |
| `Claim` | 주장 문장, 강도, 신뢰도 | `SUPPORTED_BY`, `CONTRADICTED_BY` |
| `EvidenceSpan` | 원문 위치, 인용문, 페이지/섹션, 추출 방식 | `EVIDENCE_FOR` |
| `Dataset` / `Benchmark` | 버전, 태스크, 라이선스, 분할 | `EVALUATES_ON`, `USES_DATASET` |
| `Metric` / `Result` | 값, 단위, 조건, seed | `MEASURED_BY`, `UNDER_CONDITION` |
| `ResearchQuestion` / `Hypothesis` | 범위, 신규성, 검증 계획 | `MOTIVATED_BY`, `TESTED_BY` |
| `Experiment` / `Run` | 코드 SHA, 환경, seed, 상태, 산출물 | `TESTS`, `GENERATES` |
| `LearningAsset` | 독자 수준, 목표, 출처 묶음 | `DERIVED_FROM` |

### 필수 관계 규칙

1. `Claim`은 최소 하나 이상의 `EvidenceSpan` 없이는 “검증됨” 상태가 될 수 없다.
2. 성능 `Result`는 `Dataset`, `Metric`, 실행/논문 조건을 함께 가져야 비교 가능하다.
3. `Hypothesis`는 관련 논문·상충 증거·평가 계획을 연결해야 검토 대기열로 이동할 수 있다.
4. 모든 파생 산출물은 `DERIVED_FROM` 체인을 통해 원천 artifact와 모델/프롬프트 버전까지 역추적 가능해야 한다.

## 6. 데이터 수명주기와 품질 게이트

```mermaid
stateDiagram-v2
  [*] --> Discovered
  Discovered --> Fetched: 출처/라이선스 확인
  Fetched --> Normalized: 파싱·식별자 정규화
  Normalized --> Deduplicated: 제목/DOI/해시 검사
  Deduplicated --> Analyzed: 구조화·근거 추출
  Analyzed --> Verified: 규칙/샘플 인간 검토
  Verified --> Indexed: Graph + Vector + 검색 문서
  Verified --> Quarantined: 오류·저작권·보안 이슈
  Indexed --> Superseded: 새 버전/철회
```

수집 단위마다 다음을 기록한다: source URL, 수집 시간, 콘텐츠 해시, 파서 버전, 저작권/라이선스 상태, 추출 성공률, 중복 판정 근거, 처리 작업 ID. 문서 수정·철회·새 버전은 덮어쓰지 않고 버전 관계로 보존한다.

## 7. Multi-Agent Research Core

에이전트는 독립적인 “자율 인격”이 아니라 공용 온톨로지와 작업 계약을 사용하는 역할 기반 worker다. 모든 호출은 `task_id`, 입력 artifact ID, 정책, 모델/프롬프트 버전, 출력 스키마, 근거 목록을 남긴다.

| 역할 | 입력 | 출력 | 자동 실행 권한 |
|---|---|---|---|
| Scout | 소스 설정/쿼리 | 수집 후보 | 허용 |
| Curator | 원본·메타데이터 | 정규화/중복/태그 | 허용 |
| Analyst | 검증된 artifact | 요약, 방법·결과 구조화, 근거 | 허용(초안) |
| Synthesizer | 지식 그래프/RAG | 비교표, 연구 동향 | 허용(초안) |
| Gap Agent | 비교/상충 근거 | Gap·가설 후보와 검증 계획 | 허용(후보) |
| Learning Agent | 승인된 근거 묶음 | 학습 경로·노트·퀴즈 | 허용(초안) |
| Code Agent | 승인된 실험 계획 | 코드 변경 제안/PR 초안 | 샌드박스만 |
| Experiment Agent | 승인된 코드/설정 | 실행 로그·지표·아티팩트 | 격리 환경만 |
| Reviewer | 모든 산출물 | 인용/재현성/과장 경고, 판정 | 외부 변경 금지 |
| Reporter | 검증 결과 | 대시보드·메일 초안 | 발송은 승인 후 |

## 8. 승인 및 안전 정책

| 작업 | 기본 정책 | 승인 주체 |
|---|---|---|
| 공개 API/RSS 수집 | 레이트 제한과 출처별 정책 내 자동 | 시스템 |
| 유료 API 호출 | 일일/월간 예산 내 자동, 초과 시 중단 | 연구 책임자 |
| 이메일/Slack/Teams 발송 | 초안 생성 후 승인 또는 허용된 정기 리포트 | 사용자 |
| 외부 코드 다운로드 | 허용 목록/라이선스/악성 검사 후 격리 | 시스템 + 필요 시 사용자 |
| 코드 실행 | 별도 Conda env, 네트워크/경로/시간 제한 | 사용자 승인 |
| 데이터셋 다운로드 | 라이선스·용량·개인정보 검사 | 사용자 승인 |
| 연구 결론/투고 문서 | reviewer 통과 + 인간 검토 | 연구 책임자 |

## 9. 연구 품질·재현성 기준

- 인용 가능 주장에는 원문 위치, 문서 버전, 추출 시각을 보관한다.
- 비교는 같은 데이터셋 버전·metric·계산 예산·평가 프로토콜인지 먼저 검사한다.
- 실험 실행은 `environment.yml`, 의존성 lock, 코드 SHA, config, random seed, 하드웨어/OS 정보를 기록한다.
- 검증 agent는 수치 불일치, 단위 오류, 누락된 baseline, 통계적 불확실성, 데이터 누수, 과장된 인과 주장을 경고한다.
- 저널 후보 산출물에는 관련연구 커버리지, novelty trace, 재현 패키지, limitation/ethics 섹션 체크리스트를 적용한다.

## 10. 단계별 구현 로드맵과 완료 기준

| Phase | 기능 | 완료 기준 |
|---|---|---|
| 0 | 설계/정책/온톨로지 | 본 문서 승인, 소스·알림·모델 정책 결정 |
| 1 | Research Data 수집 | 최소 3개 소스의 증분 수집, 중복·로그·재시도 검증 |
| 2 | Paper Intelligence | 구조화 요약과 근거 span, 비교 가능한 결과 추출 |
| 3 | Research Memory/RAG | 근거 기반 질의, 문서/버전/관계 추적 |
| 4 | Multi-Agent Core | 역할별 작업 계약·큐·감사 로그·실패 복구 |
| 5 | Learning Generator | 출처가 달린 학습 경로·요약·구현 가이드 |
| 6 | Gap/Idea | 검증 계획을 포함한 Gap 후보와 reviewer 점검 |
| 7 | Research-to-Code | 승인된 계획에서 재현 가능한 코드 스캐폴드 |
| 8 | Experiment | 격리 실행, 결과/환경/아티팩트 추적 |
| 9 | Reviewer | 인용·재현성·통계·안전성 게이트 |
| 10 | n8n Automation | 예약·실패 알림·승인 워크플로우·재실행 |
| 11 | Dashboard/Notification | 큐/품질/비용/연구 현황과 승인 리포트 |
| 12 | Autonomous Loop | 정책 한도 내 수집→가설→검증 후보 순환, 정기 감사 |

## 11. 초기 프로젝트 구조 (구현 승인 후)

```text
ai-research-harness/
  apps/                 # API, dashboard
  packages/
    core/               # 도메인 모델, 정책, 작업 계약
    ingestion/          # 소스 connector와 정규화
    intelligence/       # 파싱, 근거 추출, 비교
    memory/             # graph, vector, retrieval
    agents/             # 역할별 agent workflow
    experiments/        # 실행/추적/검증 adapter
  configs/              # 소스, 스케줄, 정책, 모델 설정
  data/                 # git 제외: raw, derived, artifacts
  tests/
  docs/
  environment.yml
  .env.example
```

## 12. Phase 1 착수 전 결정 사항

아래 항목은 구현 전에 사용자 승인이 필요한 정책 선택이다.

1. 우선 연구 주제/키워드 및 언어 범위 (예: agentic AI, RAG, embodied AI).
2. 첫 수집 소스 허용 목록 (권장: arXiv, OpenAlex, Semantic Scholar, Papers with Code, GitHub, 공식 연구 블로그/RSS).
3. 사용할 LLM 공급자와 월간 예산/개인정보 정책.
4. 보고 주기와 수신 채널 (초기에는 대시보드 + 이메일 초안 권장).
5. 자동 실행의 허용 범위: 수집만, 분석까지, 또는 격리된 실험까지.
6. PostgreSQL 설치 가능 여부 및 n8n 실행 방식 (Docker Desktop/로컬/원격).

## 13. Phase 1 제안 범위

승인 시 첫 구현은 수집 파이프라인으로 제한한다.

- Conda 환경과 기본 프로젝트 뼈대 생성
- arXiv + OpenAlex + GitHub(선택) 커넥터
- 키워드 기반 증분 수집, DOI/arXiv ID/해시 중복 제거
- 원본 메타데이터와 수집 감사 로그 저장
- 수동 실행 CLI 및 일일 스케줄 초안
- 간단한 수집 현황 화면 또는 보고 파일

Phase 1에서는 아직 자동 이메일 발송, 에이전트 자율 가설 생성, 외부 코드 실행을 활성화하지 않는다.
