# Phase 1 — Research Data Collection Architecture

## 1. 목적과 완료 정의

Phase 1은 연구 질문에 맞는 논문·기술 아티팩트의 **증분 수집, 정규화, 중복 통합, 출처 추적**을 제공한다. 이 단계의 결과는 분석이나 RAG가 아니라, 이후 단계가 신뢰할 수 있는 `Canonical Paper` 및 `Source Record` 데이터셋이다.

### 완료 기준

- 허용된 각 출처가 키워드/기간 기준으로 증분 수집된다.
- 원본 응답과 수집 시각, 요청 파라미터, 라이선스/접근 상태가 보존된다.
- 동일 논문의 다중 출처 레코드가 DOI/arXiv ID 우선 규칙으로 하나의 canonical paper에 연결된다.
- 자동 병합이 불확실한 경우에는 자동 병합하지 않고 검토 큐로 이동한다.
- 재실행해도 새 레코드만 처리하는 idempotent 수집과 재시도/레이트 제한이 동작한다.

## 2. 범위 및 원칙

### 수집 범위

1. **학술 메타데이터**: arXiv, Semantic Scholar, OpenAlex, Crossref, IEEE Xplore, ACM Digital Library, ACL Anthology, PubMed 및 향후 전문 DB.
2. **기술 아티팩트**: GitHub, Hugging Face, Papers with Code, 공식 framework/연구 블로그, 주요 AI 기업 연구 블로그, 학회 발표 자료.

초기 수집은 공개 API, RSS, 공식 데이터 저장소가 제공하는 **메타데이터와 공개 링크**만 대상으로 한다. 유료 또는 기관 구독 원문은 접근권한·라이선스가 확인된 경우에만 링크/메타데이터를 수집하며, 웹 자동 탐색이나 일괄 PDF 다운로드는 하지 않는다.

### 핵심 원칙

- 원본(source record)과 정규화된 canonical record를 절대 혼동하지 않는다.
- 출처별 결측값은 억지로 채우지 않고 `null`과 provenance로 보존한다.
- 인용 수, GitHub star 등 시간에 따라 변하는 수치는 `observed_at`을 가진 관측값으로 저장한다.
- 논문과 코드/블로그는 모두 `ResearchArtifact`로 확장 가능하지만, Phase 1의 병합 단위는 `Paper`이다.
- 수집기에는 분석/LLM을 넣지 않는다. 비결정적 제목 유사도 판정은 명시적 점수·버전과 함께 기록한다.

## 3. 구성도

```mermaid
flowchart LR
  C[Source catalog & query profiles] --> O[Orchestrator]
  O --> R[Rate-limit / retry / checkpoint]
  R --> A[Academic collectors]
  R --> T[Technical collectors]
  A --> X[Immutable raw response store]
  T --> X
  X --> M[Source adapters / field mapping]
  M --> S[SourceRecord store]
  S --> I[Identifier resolver]
  I --> D[Deterministic dedupe]
  D --> F[Scored candidate matching]
  F -->|high confidence| P[Canonical Paper & aliases]
  F -->|ambiguous| H[Human review queue]
  H --> P
  P --> E[Events & quality metrics]
  E --> N[Phase 2 / 3 consumers]
```

## 4. 수집기 계층 구조와 계약

```text
Collector
├── PaperCollector
│   ├── ArxivCollector
│   ├── SemanticScholarCollector
│   ├── OpenAlexCollector
│   ├── CrossrefCollector
│   ├── IeeeXploreCollector          # API 키·권한이 있을 때만 활성화
│   ├── AcmCollector                 # 라이선스/공식 feed 방식 검증 후 활성화
│   ├── AclAnthologyCollector
│   ├── PubMedCollector
│   └── ConferenceCollector           # 행사별 공식 프로그램/RSS adapter
└── TechnicalCollector
    ├── GitHubCollector
    ├── HuggingFaceCollector
    ├── PapersWithCodeCollector
    ├── RssBlogCollector
    └── ConferenceMaterialCollector
```

모든 collector는 다음 공통 계약을 만족한다.

```python
class Collector(Protocol):
    source: SourceName

    def validate_profile(self, profile: QueryProfile) -> None: ...
    def discover(self, profile: QueryProfile, checkpoint: Checkpoint | None) -> Page[RawItem]: ...
    def fetch_detail(self, external_id: str) -> RawItem | None: ...
    def healthcheck(self) -> SourceHealth: ...
```

`discover`는 네트워크 레코드 자체가 아니라 source ID, 원본 payload, HTTP 메타데이터, 페이지 커서, 수집 시각을 가진 `RawItem`을 반환한다. 공통 adapter가 raw item을 `SourceRecord`로 매핑한다. 페이지 커서는 수집 성공 뒤 원자적으로 저장하므로, 작업 재개 시 누락/중복을 최소화한다.

## 5. 출처 등록부(Source Catalog)

출처 등록부는 코드가 아닌 설정으로 관리한다. 각 행에는 owner, base URL, 인증 방식, 허용 쿼리, 페이지 방식, rate policy, 저작권/재배포 정책 URL, 활성화 상태, 마지막 검증일을 둔다.

| 우선순위 | 출처 | 역할 | Phase 1 상태 |
|---|---|---|---|
| P0 | arXiv | 최신 preprint와 버전/카테고리 | 활성화 |
| P0 | OpenAlex | 폭넓은 서지 그래프, 식별자 교차확인 | 활성화 |
| P0 | Crossref | DOI 메타데이터 보강 | 활성화 |
| P1 | Semantic Scholar | 인용/참고문헌·외부 ID 보강 | API key 준비 후 활성화 |
| P1 | GitHub | 구현 저장소 후보 | 활성화(토큰 선택) |
| P1 | ACL Anthology | NLP/CL 전문 메타데이터 | 활성화 |
| P2 | PubMed | 생의학·의료 AI 확장 | 주제 승인 후 활성화 |
| P2 | Hugging Face / Papers with Code | 모델·데이터셋·코드 연결 | API/정책 점검 후 활성화 |
| P3 | IEEE Xplore / ACM DL | 고품질 venue 메타데이터 | 기관/API 권한 승인 후 활성화 |
| P3 | 공식 블로그/학회 발표자료 | 기술 동향 | 허용 목록 RSS만 활성화 |

arXiv는 검색 쿼리, ID 목록, offset, 결과 수를 가진 공식 query API를 제공하므로 증분 검색의 기준 소스로 쓴다. Semantic Scholar는 DOI·arXiv·ACL·PMID 등의 외부 ID로 논문을 지정할 수 있으므로 식별자 보강에 특히 적합하다. OpenAlex는 works 중심의 연결 그래프 API이며, Crossref는 DOI `works` 메타데이터 보강에 사용한다. ACL Anthology는 공식 저장소에서 메타데이터와 접근용 Python 패키지를 제공한다. IEEE Xplore API는 별도 API key 발급 및 권한 검토를 전제로 하며, 약관이 허용하지 않는 로봇/일괄 다운로드는 사용하지 않는다.

## 6. 저장 모델

### 6.1 원본 및 작업 감사 테이블

| 테이블 | 불변성 | 핵심 필드 |
|---|---|---|
| `collection_run` | append-only | run_id, profile_id, source, 시작/종료, 상태, 코드 버전 |
| `raw_response` | append-only | raw_id, run_id, source, external_id, payload hash, 저장 경로, HTTP 상태, fetched_at |
| `source_record` | versioned | source_record_id, raw_id, source, external_id, normalized payload, mapper_version |
| `checkpoint` | mutable | source + profile, cursor/watermark, last_success_at |
| `source_health` | time-series | 지연, 성공률, rate-limit, schema error |

원본 JSON/XML/HTML은 `data/raw/{source}/{yyyy-mm-dd}/{sha256}.json`으로 저장하고, DB에는 해시와 상대 경로만 저장한다. 원문 PDF는 Phase 1 기본 범위 밖이다.

### 6.2 Canonical Paper Schema

요청한 필드는 유지하되, 병합과 재현성을 위해 아래 필드를 추가한다.

```yaml
Paper:
  paper_id: "pap_<ULID>"              # 내부 불변 ID
  title: string
  title_normalized: string
  authors:
    - name: string
      orcid: string | null
      source_author_ids: object
  abstract: string | null
  publication_date: date | null
  date_precision: day | month | year | unknown
  venue: string | null
  venue_type: journal | conference | preprint | repository | unknown
  categories: [string]
  url: string | null
  pdf_url: string | null                # 합법적 공개 URL만
  citation_count: integer | null
  citation_observations:
    - source: string
      value: integer
      observed_at: datetime
  github_url: string | null
  identifiers:
    doi: string | null
    arxiv_id: string | null
    pmid: string | null
    pmcid: string | null
    acl_id: string | null
    semantic_scholar_id: string | null
    openalex_id: string | null
    ieee_document_id: string | null
  source: canonical_source              # 대표 출처; 원 출처는 provenance에 모두 유지
  provenance:
    - source: string
      external_id: string
      source_record_id: string
      fields_supplied: [string]
      retrieved_at: datetime
  merge_status: auto_merged | human_verified | review_required
  created_at: datetime
  updated_at: datetime
```

`paper_id`는 DOI를 직접 쓰지 않는다. DOI가 없는 preprint와 후속 저널판을 연결하거나 분리할 수 있도록 내부 ULID를 쓰며, 외부 식별자는 별도 unique alias 테이블에서 관리한다.

### 6.3 보조 모델

```yaml
SourceRecord:
  source_record_id: "src_<ULID>"
  source: arxiv | openalex | crossref | semantic_scholar | ...
  external_id: string
  raw_id: string
  canonical_paper_id: string | null
  payload: object
  mapper_version: string
  retrieved_at: datetime

ArtifactLink:
  link_id: "lnk_<ULID>"
  paper_id: string
  artifact_type: github_repo | hf_model | hf_dataset | code_demo | slides | blog
  url: string
  confidence: float
  relation: implements | accompanies | mentions | benchmarked_by
  evidence_source_record_id: string
  status: auto | verified | rejected
```

## 7. 정규화 규칙

1. Unicode는 NFKC로 정규화하고, 저장용 원문과 비교용 정규화 텍스트를 분리한다.
2. DOI는 URL/prefix를 제거하고 lower-case canonical form으로 저장한다.
3. arXiv ID는 버전(`vN`)과 base ID를 모두 저장한다. 병합 키에는 base ID, source record에는 버전을 사용한다.
4. 날짜는 ISO-8601과 정밀도(day/month/year)를 함께 저장한다. `submitted`, `published`, `online`, `issued`는 출처별 원 값을 보존하고 canonical publication date 선택 규칙을 기록한다.
5. 저자 순서와 원문 표기는 보존하되, 매칭용 `family + initials`를 별도로 만든다. 이름만으로는 저자 동일성을 단정하지 않는다.
6. 카테고리는 source-native 값과 시스템 taxonomy 값을 모두 저장한다.
7. URL은 canonical landing page와 lawful open PDF URL을 구분한다.
8. citation count는 출처 간 충돌을 평균내지 않는다. 최신 관측값 및 출처별 관측 이력을 제공한다.

## 8. 중복 제거 및 병합 정책

### 8.1 3단계 판정

| 단계 | 규칙 | 결과 |
|---|---|---|
| A. 확정 ID | 동일 DOI, arXiv base ID, PMID/PMCID, ACL ID | 자동 병합 |
| B. 강한 서지 일치 | 정규화 제목 완전 일치 + 첫 저자 + 연도 허용오차 | 자동 병합 또는 후보 |
| C. 유사도 후보 | 제목 token/embedding 유사도 + 저자 overlap + 날짜 + venue | 점수 기반 검토 |

### 8.2 후보 점수

`score = 0.70 × title_similarity + 0.15 × author_overlap + 0.10 × date_agreement + 0.05 × venue_agreement`

- `score ≥ 0.97`: 자동 병합 가능. 단, 제목이 너무 짧거나 저자가 전혀 다르면 검토 큐로 보낸다.
- `0.88 ≤ score < 0.97`: 검토 큐에 보내고 사용자 확인 전에는 alias를 연결하지 않는다.
- `< 0.88`: 별개 논문으로 유지한다.

논문 제목이 같아도 preprint와 저널 확장판은 동일 paper로 단정하지 않는다. 제목·저자·내용·명시적 DOI/arXiv 관계가 충분할 때 `IS_VERSION_OF` 또는 `EXTENDED_VERSION_OF` 관계로 보존하는 것이 기본이다.

### 8.3 병합의 field precedence

값 하나를 고를 때에는 사전 정의된 필드별 precedence를 적용하되, 모든 후보값은 provenance에 남긴다.

| 필드 | 우선 출처 |
|---|---|
| DOI / 저널 venue | Crossref → OpenAlex → publisher/API |
| arXiv version / PDF | arXiv |
| citation count | Semantic Scholar 또는 OpenAlex의 최신 관측 (혼합 금지) |
| PMID/PMCID / 의학 용어 | PubMed |
| ACL venue/PDF | ACL Anthology |
| 코드 링크 | 논문 본문/공식 project page → Papers with Code → GitHub 후보 |

각 merge는 `merge_decision` 테이블에 알고리즘 버전, 점수, 특징값, 결정자(auto/user), 이전/이후 링크를 기록한다. 사용자의 분리/병합 결정은 이후 매칭 규칙의 평가 데이터로만 사용하며 자동 임계값을 즉시 바꾸지는 않는다.

## 9. 증분 수집과 운영 흐름

```mermaid
sequenceDiagram
  participant S as Scheduler
  participant C as Collector
  participant L as Rate limiter
  participant R as Raw store
  participant N as Normalizer
  participant D as Dedupe
  S->>C: profile + last checkpoint
  C->>L: request permit
  L-->>C: allowed / wait
  C->>R: append raw response + hash
  R->>N: raw_id event
  N->>D: SourceRecord + identifiers
  D-->>D: match/merge/review
  D->>S: persist checkpoint after commit
```

### Query Profile 예시

```yaml
profile_id: ai_agents_daily
keywords:
  include: ["AI agent", "agentic AI", "multi-agent system"]
  exclude: ["biological agent"]
categories: [cs.AI, cs.CL, cs.LG]
date_window: rolling_7d
sources: [arxiv, openalex, crossref, semantic_scholar]
max_items_per_source: 250
schedule: "0 6 * * *"                 # Asia/Seoul; 구현 시 timezone 명시
```

수집은 넓은 후보 발견(discovery) 후 상세 보강(enrichment) 순서로 실행한다. 한 출처의 장애는 run 전체를 실패시키지 않고 source별 상태를 `partial`로 남긴다. 429/5xx는 `Retry-After` 우선, 그렇지 않으면 exponential backoff + jitter를 사용한다. 4xx 인증/스키마 오류는 재시도하지 않고 운영 알림을 만든다.

## 10. 데이터 품질·관측 지표

| 지표 | 정의 | 경보 기준 예시 |
|---|---|---|
| 수집 신선도 | 마지막 성공 수집 이후 시간 | daily profile에서 30시간 초과 |
| 매핑 완전성 | title·외부 ID·URL·날짜 중 존재 비율 | 95% 미만 |
| 중복률 | 후보 중 canonical에 연결된 비율 | 갑작스런 2배 변동 |
| 모호 병합률 | review queue / 전체 후보 | 10% 초과 |
| API 오류율 | source별 4xx/5xx/429 | 5% 초과 |
| provenance 완전성 | raw_id와 source record 연결 비율 | 100% 미만은 오류 |

샘플링 검증은 매주 자동 병합의 1~5%와 모든 고영향 record(많은 인용/코드 링크)를 사람이 확인한다. 이 표본으로 precision/recall을 측정하고 임계값 변경은 승인 절차를 거친다.

## 11. 보안·저작권·접근 정책

- API key는 환경 변수/비밀 저장소에만 보관하며 raw response, 로그, Git에 기록하지 않는다.
- 출처별 User-Agent, 연락처, rate limit을 명시한다.
- robots.txt/이용 약관을 우회하지 않는다. API가 있는 출처는 API를 우선한다.
- 기관 구독은 사용자 개인 자격증명을 수집기에 주입하지 않는다. 공식 API 계약 또는 아래의 **사용자 개시형 기관 세션 접근**만 사용한다.
- PDF와 웹페이지 전체를 원본 저장소에 무단 복제하지 않는다. 공개 라이선스와 승인된 다운로드 정책은 후속 Paper Intelligence 단계에서 별도 처리한다.
- GitHub 저장소는 메타데이터/README 링크 수집부터 시작하며 clone 및 코드 실행은 Phase 7/8 승인 전까지 금지한다.

### 11.1 사용자 개시형 기관 세션 접근 (IEEE/ACM/도서관 프록시)

학교 도서관의 SSO, EZproxy, Shibboleth/SAML 등으로 얻는 전자문헌 접근은 API key와 별개로 다룬다. 시스템은 로그인 정보를 수집·저장·재현하지 않고, 사용자가 직접 인증한 **전용 브라우저 프로필 내부 세션**만 제한적으로 이용한다.

```mermaid
sequenceDiagram
  participant U as 사용자
  participant B as 전용 Research Browser Profile
  participant L as 학교 도서관 / SSO / Proxy
  participant P as IEEE·ACM 등 Publisher
  participant G as Access Gateway
  participant C as Collector
  U->>B: 도서관 페이지를 직접 열고 SSO 로그인
  B->>L: 사용자 인증 및 MFA
  L->>P: 기관 구독 접근 승인
  P-->>B: 브라우저 관리 세션
  U->>G: "기관 세션 검사/수집 시작" 명시적 실행
  G->>B: 허용된 도메인 접근 가능 여부만 확인
  G->>C: 검증된 접근 상태 + 정책 전달
  C->>P: 허용된 메타데이터/사용자 승인 다운로드 요청
  P-->>C: 결과 또는 재인증 요구
  C-->>U: 수집 결과 / 재로그인 알림
```

**금지사항**

- 학교 ID·비밀번호·MFA 코드의 입력/저장/자동 로그인을 요구하지 않는다.
- 쿠키, session token, SAML assertion을 추출하여 파일·DB·로그·다른 브라우저에 저장하거나 전송하지 않는다.
- 개인 브라우저의 기존 프로필을 읽지 않는다. 시스템 전용 profile만 사용한다.
- publisher/API 약관이 허용하지 않는 대량 full-text 다운로드, robots 우회, CAPTCHA 우회, 세션 공유를 하지 않는다.

**허용 방식**

1. 시스템이 만든 별도 `Research Access` 브라우저 profile에서 사용자가 직접 학교 SSO 로그인을 완료한다.
2. Access Gateway는 해당 profile에서 `access check`를 실행해 기관 접근 페이지가 열리는지만 검사한다. 검사 결과는 `authorized / expired / unavailable`만 저장한다.
3. 사용자가 수집 실행을 명시적으로 승인하면, publisher별 정책에 맞춰 검색 결과·서지 메타데이터·허용된 export만 수집한다.
4. 세션 만료/MFA/약관 동의 화면이 나오면 작업은 `WAITING_FOR_USER_AUTH` 상태로 중단되며, 사용자가 같은 profile에서 인증을 마친 뒤 재개한다.

#### Access Gateway 데이터 계약

```yaml
InstitutionAccessProfile:
  profile_id: "inst_<ULID>"
  institution_label: "사용자가 지정한 학교명"
  browser_profile_path: "로컬 전용 경로; DB에는 식별자만 저장"
  allowed_domains: ["ieeexplore.ieee.org", "dl.acm.org"]
  allowed_operations: ["metadata_search", "metadata_export"]
  fulltext_policy: "manual_only | license_permitted"
  status: "authorized | expired | unavailable | policy_blocked"
  last_checked_at: datetime
  expires_at_hint: datetime | null
  consented_at: datetime
  terms_url: string

AccessAuditEvent:
  event_id: "acc_<ULID>"
  profile_id: string
  user_action: "authorize | run | pause | revoke"
  publisher: string
  operation: string
  result: "success | auth_required | denied | failed"
  item_count: integer
  occurred_at: datetime
```

이 구조에서 `browser_profile_path`와 실제 세션 데이터는 로컬 운영체제 권한으로만 보호한다. DB/대시보드에는 profile ID와 상태만 보이며 cookie 값이나 인증 header는 절대 남지 않는다.

## 12. 구현 순서 (승인 후)

1. Conda 환경, PostgreSQL 스키마, source catalog, raw/audit 저장 계층.
2. `Collector` 인터페이스, 수동 CLI, run/checkpoint/retry 공통 계층.
3. arXiv → OpenAlex → Crossref collector와 각 mapper/계약 테스트.
4. 확정 식별자 기반 병합과 canonical paper/alias UI 또는 CSV 검토 큐.
5. Semantic Scholar 및 GitHub/ACL Anthology 보강.
6. 스케줄러, 품질 대시보드, 일일 수집 보고 초안.

### Phase 1 수용 테스트

- 동일 논문이 arXiv/OpenAlex/Crossref에 존재할 때 하나의 `paper_id`와 세 `SourceRecord`로 표현된다.
- DOI가 없는 arXiv 논문은 arXiv base ID로 재실행해도 중복 생성되지 않는다.
- 제목이 유사하지만 다른 논문은 자동 병합되지 않고 검토 큐로 이동한다.
- 강제 중단 뒤 재실행해도 마지막 커밋된 checkpoint 이후만 수집한다.
- 어떤 canonical 필드도 provenance 없이 생성되지 않는다.

## 13. 구현 시작 전 사용자 승인 항목

1. 초기 연구 키워드, 제외 키워드, 분야 taxonomy.
2. P0 출처(arXiv/OpenAlex/Crossref) 활성화 승인과 P1 출처의 API key 보유 여부.
3. PostgreSQL 설치 또는 Docker Desktop 사용 가능 여부.
4. 일일 수집 시간, 항목 상한, 저장 용량 상한.
5. IEEE/ACM 기관 API 계약 또는 구독 액세스의 사용 허가 여부.
6. 초기 보고 방식: 콘솔/CSV, 로컬 대시보드, 이메일 초안 중 선택.

## 14. 공식 접근 문서

API key 발급 절차, 권한 범위, 환경 변수 정책은 별도 [API 획득 및 접근 가이드](PHASE_1_API_ACQUISITION_GUIDE.md)를 따른다.

- [arXiv API user manual](https://github.com/arXiv/arxiv-docs/blob/develop/source/help/api/user-manual.md)
- [OpenAlex API reference](https://help.openalex.org/api/)
- [Semantic Scholar Academic Graph API](https://api.semanticscholar.org/api-docs/graphs)
- [Crossref REST API](https://api.crossref.org/)
- [ACL Anthology official data repository](https://github.com/acl-org/acl-anthology/)
- [IEEE Xplore API getting started](https://developer.ieee.org/getting_started)
- [IEEE Xplore legal information](https://ieeexplore.ieee.org/Xplorehelp/overview-of-ieee-xplore/legal-information)

---

## 15. [Phase 1 고도화] 자연어 연구 컨텍스트 & 데이터 특성 기반 지능형 전수 수집 엔진

단순 단일 키워드 검색을 넘어, **사용자가 보유한 데이터의 성격(Data Characteristics)** 과 **자연어로 기술된 연구 주제(Topic Description)** 를 바탕으로 **IEEE Top 저널 등재에 필요한 모든 유사/경쟁 논문들을 전수 수집** 하는 지능형 수집 엔진이 구축되었습니다.

### 15.1 핵심 구조
- **입력**: `topic_description` (자연어 연구 주제), `data_characteristics` (데이터 모달리티, 노이즈, 스케일 등), `target_venue` (IEEE Transactions 등)
- **다각도 쿼리 확장**: 주제 쿼리, 데이터 중심 벤치마크 쿼리, 최신 SOTA 베이스라인 쿼리, IEEE 특화 쿼리 자동 분해
- **7대 학술 채널 + Hybrid RAG 전수 수집**: arXiv, Semantic Scholar, OpenAlex, Crossref 등 다중 채널 일괄 수집
- **Deduplication & 스코어링**: 100% 무손실 중복 병합 및 Topic Fit(40%) + Data Compatibility(30%) + Venue Prestige(30%) 하이브리드 리랭킹
- **CLI 명령어**: `python -m apps.cli.main harvest-papers --topic "<주제>" --data "<데이터특성>" --limit 10`

