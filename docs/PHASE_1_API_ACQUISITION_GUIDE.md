# Phase 1 — 데이터 소스 API 획득 및 접근 가이드

## 1. 먼저 준비할 것

Phase 1의 첫 번째 실행에는 **arXiv, OpenAlex, Crossref**만으로 충분하다. 이 중 API key가 필수인 것은 없으며, Crossref에는 연락 가능한 이메일을 `mailto` 또는 User-Agent에 넣는다. Semantic Scholar와 GitHub는 안정적인 운영을 위해 읽기 전용 키/토큰을 추가한다.

키는 코드, `config/*.yaml`, notebook, Git 저장소, 채팅에 붙여넣지 않는다. 향후 구현에서는 각 키를 환경 변수 또는 Windows Credential Manager에서만 읽는다.

```text
# .env.example — 실제 값은 넣지 않고 Git에 커밋 가능
CONTACT_EMAIL=researcher@example.org
OPENALEX_API_KEY=
SEMANTIC_SCHOLAR_API_KEY=
GITHUB_TOKEN=
HF_TOKEN=
NCBI_API_KEY=
IEEE_XPLORE_API_KEY=
```

`.env`는 `.gitignore`에 포함한다. 수집 전용 토큰은 **read-only, 최소 권한, 만료일 설정, 수집기 전용 이름**으로 생성한다. 유출되면 해당 공급자 화면에서 즉시 revoke/rotate 하고 수집기를 중지한다.

## 2. API/접근 현황 요약

| 출처 | 초기 수집에 키 필요 | 획득/사용 위치 | 권장 설정 | Phase 1 권장 |
|---|---:|---|---|---|
| arXiv | 아니오 | [공식 API 매뉴얼](https://github.com/arXiv/arxiv-docs/blob/develop/source/help/api/user-manual.md) | 키 없이 저속 증분 수집 | 즉시 사용 |
| OpenAlex | 아니오(기본), 선택 | [API 인증/레이트 문서](https://docs.openalex.org/api-entities/works) | 키/정책은 운영 전 공식 docs에서 확인 | 즉시 사용 |
| Crossref | 아니오 | [REST API access](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/) | `mailto`/agent로 Polite pool | 즉시 사용 |
| Semantic Scholar | 선택이나 권장 | [API portal](https://www.semanticscholar.org/product/api) → **Request an API Key** | `x-api-key`, 읽기 전용 | 키 수령 후 |
| GitHub | 아니오(공개 검색), 권장 | GitHub Settings → Developer settings → Personal access tokens | Fine-grained, 공개 메타데이터만 | 토큰 생성 후 |
| ACL Anthology | 아니오 | [공식 metadata repo](https://github.com/acl-org/acl-anthology/) | 공식 메타데이터/패키지 사용 | 즉시 사용 |
| PubMed / NCBI | 저속은 아니오, 3 RPS 초과 시 필요 | NCBI 로그인 → Account settings → **API Key Management** | `tool`, `email`, `api_key` | 주제 승인 후 |
| Hugging Face | 공개 메타데이터는 선택, gated/private는 필요 | [Settings → Access Tokens](https://huggingface.co/settings/tokens) | fine-grained 또는 read-only | 필요 시 |
| Papers with Code | 보장된 공식 API로 전제하지 않음 | 공식 웹/약관을 재검증 | 링크 보강만, 무단 크롤링 금지 | 후속 검토 |
| IEEE Xplore | 예 | [IEEE API portal 신청](https://developer.ieee.org/getting_started) | 기관/계약 승인, API key | 승인 후 |
| ACM Digital Library | 기관별 계약 확인 필요 | 기관 도서관/ACM 담당자 | 공식 제공 API/피드만 | 승인 후 |
| 공식 연구 블로그·학회 자료 | 대체로 아니오 | 허용된 공식 RSS/뉴스레터 | 도메인 allow-list | 승인 후 |

## 3. 출처별 발급·설정 절차

### 3.1 arXiv — 키 없이 시작

1. 키 발급은 필요 없다.
2. `https://export.arxiv.org/api/query`의 검색 API를 사용한다.
3. 키워드, 카테고리, 제출일 범위로 쿼리하고 `start`, `max_results` 기반 페이지네이션을 쓴다.
4. 요청은 작게 나누고, source catalog에 User-Agent와 요청 간격을 명시한다.

arXiv API는 검색 쿼리·ID 목록·페이지 offset/result 수를 지원한다. 이는 신규 preprint 수집의 기준 소스로 충분하다. [공식 매뉴얼](https://github.com/arXiv/arxiv-docs/blob/develop/source/help/api/user-manual.md)

### 3.2 OpenAlex — 공개 API부터, 운영 키는 별도 검증

1. 우선 `https://api.openalex.org/works`로 공개 메타데이터를 수집한다.
2. 실제 운영 전에는 [OpenAlex API reference](https://help.openalex.org/api/)의 Authentication/Rate limits 페이지에서 현재 인증 정책과 키 발급 절차를 확인한다.
3. 키를 사용하는 경우 `OPENALEX_API_KEY`에만 저장하고, repository·로그·URL에 포함하지 않는다.
4. `works`의 DOI, OpenAlex ID, publication date, authorship, concepts/topics를 수집해 arXiv/Crossref와 교차 확인한다.

OpenAlex는 works·authors·sources·institutions·topics를 연결한 REST API다. [공식 API reference](https://help.openalex.org/api/)

### 3.3 Crossref — 가입 불필요, 연락처는 반드시 지정

1. 키나 가입 없이 `https://api.crossref.org/works`를 사용할 수 있다.
2. 모든 요청에 시스템 운영자 이메일을 `mailto=<email>` 파라미터로 넣거나 agent header에 포함한다.
3. 유료 `Metadata Plus`를 계약한 경우에만 해당 API key를 `Crossref-Plus-API-Token` 헤더로 사용한다.
4. DOI 메타데이터 보강으로만 사용하며, abstract가 제공된 경우에도 저작권 상태를 보존한다.

Crossref는 공개·Polite·Metadata Plus 접근을 구분하고 Polite 접근을 권장한다. [공식 인증 문서](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/)

### 3.4 Semantic Scholar — API key 신청 권장

1. [Semantic Scholar API portal](https://www.semanticscholar.org/product/api)에 로그인한다.
2. **Request an API Key**를 선택하고 프로젝트 용도(비상업적 연구 메타데이터 수집), 예상 요청량, 연락처를 제출한다.
3. 수령한 키는 `SEMANTIC_SCHOLAR_API_KEY`에 저장한다.
4. 요청 시 `x-api-key` HTTP header를 쓴다.
5. paper search, batch lookup, 인용/참고문헌은 수집 상한과 페이지 크기를 설정해 사용한다.

일부 endpoint는 공개 접근이 가능하지만, key 사용이 권장되며 인증 key는 더 높은/안정적인 접근을 제공할 수 있다. 초기 key의 제한 값도 변경될 수 있으므로 source catalog의 rate limit은 문서와 응답 header로 운영 중 검증한다. [공식 API 개요](https://www.semanticscholar.org/product/api), [Academic Graph API](https://api.semanticscholar.org/api-docs/graphs)

### 3.5 GitHub — Fine-grained PAT 또는 GitHub App

개인 단일 장비의 공개 repository 메타데이터 수집에는 Fine-grained personal access token(PAT)을 사용한다.

1. GitHub 로그인 → 프로필 → **Settings** → **Developer settings**.
2. **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
3. 이름은 `ai-research-harness-collector`처럼 용도를 명확히 하고, 짧은 만료일을 설정한다.
4. 공개 저장소 metadata 검색만 한다면 불필요한 repository/org 권한을 추가하지 않는다. private repository 접근은 이 Phase의 기본 범위 밖이다.
5. 생성 직후 `GITHUB_TOKEN`에 보관한다. 토큰 전체값은 재표시되지 않을 수 있으므로 안전하게 1회 저장한다.

조직 단위·장기 운영 자동화에는 개인 PAT보다 GitHub App을 선택한다. GitHub는 가능한 경우 fine-grained PAT와 최소 권한을 권장한다. [토큰 생성 공식 가이드](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens), [자격증명 보안 가이드](https://docs.github.com/en/rest/authentication/keeping-your-api-credentials-secure)

### 3.6 ACL Anthology — API key 불필요

1. [공식 `acl-org/acl-anthology` 저장소](https://github.com/acl-org/acl-anthology/)의 metadata/Python package를 사용한다.
2. 전체 mirror나 PDF 대량 다운로드는 시작하지 않는다. Phase 1에서는 metadata update만 처리한다.
3. ACL ID, venue, PDF landing URL을 SourceRecord로 저장한다.

### 3.7 PubMed/NCBI E-utilities — API key는 고속 요청에 필요

1. [NCBI 계정](https://www.ncbi.nlm.nih.gov/account/)을 만든다.
2. 로그인 후 **Account settings** → **API Key Management** → **Create an API key**.
3. `NCBI_API_KEY`에 저장하고, 모든 E-utilities 요청에 `tool=<app_name>`, `email=<contact_email>`도 포함한다.
4. 초당 3회 이하라면 key 없이 가능하지만, key를 포함하면 기본적으로 초당 10회까지 사용할 수 있다. 더 높은 한도는 NCBI에 별도 요청한다.

PubMed는 의료/생명과학 AI가 승인된 후 활성화하며, 초록·원문에 적용되는 저작권도 별도 준수한다. [NCBI E-utilities 가이드](https://www.ncbi.nlm.nih.gov/books/NBK25497/), [계정에서 API key 생성](https://www.ncbi.nlm.nih.gov/books/NBK53593/)

### 3.8 Hugging Face — 공개 Hub에는 선택, gated 자료는 read 권한

1. Hugging Face 로그인 → [Settings → Access Tokens](https://huggingface.co/settings/tokens) → **New token**.
2. 공개 metadata 탐색만 하면 토큰 없이 시작할 수 있다. gated/private model·dataset을 읽어야 할 때만 토큰을 생성한다.
3. 가능하면 특정 리소스에만 제한한 **fine-grained** token, 또는 최소 **read** role을 선택한다.
4. `HF_TOKEN`에 저장한다. write token은 절대 collector에 사용하지 않는다.

Hugging Face는 production에서 fine-grained token을 권장하며, 토큰은 유출 시 즉시 refresh/revoke 가능하다. [공식 token 가이드](https://huggingface.co/docs/hub/security-tokens)

### 3.9 IEEE Xplore — 기관/API 계약을 먼저 확인

1. 기관 도서관 또는 IEEE Xplore 계약 담당자에게 API 사용 권한과 계약 범위를 확인한다.
2. 사용이 승인되면 [IEEE developer portal](https://developer.ieee.org/getting_started)에서 계정 생성/로그인 후 application purpose와 조직 URL을 제출해 API key를 신청한다.
3. key 수령 후에만 `IEEE_XPLORE_API_KEY`로 등록하고, 계약이 허용한 metadata endpoint/쿼리량만 source catalog에 설정한다.
4. full-text 대량 다운로드, robots/agent 기반 탐색 등은 활성화하지 않는다.

IEEE Xplore API key는 발급 검토 절차가 있으며, 이용 약관은 robots 또는 intelligent agents로 콘텐츠를 체계적으로 다운로드하는 행위를 제한한다. [공식 신청 절차](https://developer.ieee.org/getting_started), [IEEE 법적 정보](https://ieeexplore.ieee.org/Xplorehelp/overview-of-ieee-xplore/legal-information)

### 3.9-A 기관 도서관 로그인 세션으로 접근하는 경우

API 계약이 없더라도 기관이 IEEE Xplore/ACM Digital Library 전자문헌 접근을 제공할 수 있다. 이 경우 구현은 API key가 아니라 **사용자 개시형 브라우저 세션**을 사용한다. 이는 계정·MFA·세션 cookie를 프로그램에 넘기는 방식이 아니다.

사용자가 해야 할 일:

1. 학교 네트워크, VPN 또는 도서관 웹사이트에 접속한다. 학교 안내에 따라 EZproxy, Shibboleth/SAML, 도서관 통합 로그인 중 해당 경로를 선택한다.
2. 시스템이 별도로 열어 주는 `Research Access` 전용 브라우저 창/profile에서 도서관 로그인을 **직접** 완료한다. 개인 주 사용 브라우저 profile은 사용하지 않는다.
3. 같은 창에서 `IEEE Xplore`, `ACM Digital Library` 페이지를 각각 열어 기관 접근이 정상인지 확인한다. 필요한 MFA/이용약관 동의도 이 창에서 직접 완료한다.
4. 시스템 대시보드에서 기관명, 허용 publisher, 작업 범위(`metadata_search`, `metadata_export`, 필요 시 `manual_fulltext_download`)를 확인한 뒤 **세션 검사**를 누른다.
5. 상태가 `authorized`이면 수집 실행을 직접 승인한다. 상태가 `expired` 또는 `auth_required`이면 전용 창으로 돌아가 다시 로그인한 후 재시도한다.
6. 연구가 끝나거나 장비를 공유할 때에는 대시보드에서 **기관 세션 연결 해제**를 누르고 전용 브라우저에서 로그아웃한다.

프로그램이 하는 일:

- 전용 브라우저 profile 안에서 사용자가 인증한 후에만, 승인된 publisher 도메인의 접근 가능 여부를 확인한다.
- 승인된 작업 범위의 검색 결과·서지 메타데이터·publisher가 제공하는 허용 export만 가져온다.
- 인증 만료, MFA, CAPTCHA, 약관 재동의 화면을 만나면 즉시 중단하고 사용자에게 재인증을 요청한다.
- 사용자 ID/비밀번호/MFA, cookie, token, SAML assertion을 DB·로그·파일로 수집하거나 다른 환경으로 복사하지 않는다.

기본 설정은 `metadata_search`와 `metadata_export`만 허용한다. full-text는 라이선스가 명확히 허용하고 사용자가 항목별 또는 배치별로 승인한 경우에만 `license_permitted`로 전환한다. IEEE는 SAML을 기관 구독 접근 방식으로 안내하지만, 실제 사용 가능한 경로와 자동화 범위는 학교와 publisher 계약에 따라 다르므로 도서관 담당자 확인이 필요하다. [IEEE SAML access 안내](https://ieeexplore.ieee.org/Xplorehelp/authentication-and-access/saml-authentication)

### 3.10 ACM, Papers with Code, 블로그/학회 자료

- **ACM Digital Library**: 표준 공개 수집 API로 가정하지 않는다. 기관 도서관/ACM 담당자에게 계약상 허용된 API, OAI-PMH, export feed 여부를 확인한 뒤 collector를 활성화한다. 그 전에는 Crossref/OpenAlex의 ACM 논문 메타데이터를 사용한다.
- **Papers with Code**: 배포 정책과 공식 접근 경로가 변할 수 있으므로, 구현 시점에 공식 API/약관을 다시 검증한다. 승인 전에는 논문이 제공하는 공식 code URL과 GitHub만 수집한다.
- **프레임워크·기업 연구 블로그/학회 자료**: API 키 대신 공식 RSS/Atom feed가 있는 허용 도메인만 source catalog에 넣는다. RSS가 없으면 개별 사이트의 robots.txt와 약관을 검토한 뒤 별도 승인을 받는다.

## 4. 운영 전 비밀 등록 체크리스트

1. 먼저 `CONTACT_EMAIL`을 설정한다.
2. Semantic Scholar key와 GitHub read-only fine-grained PAT만 추가한다.
3. 의료 분야를 활성화할 때에만 NCBI key를 추가한다.
4. Hugging Face/IEEE/ACM 키는 해당 source가 승인되고 실제 사용 시에만 추가한다.
5. 토큰마다 owner, 목적, 생성일, 만료일, rotation 예정일을 비밀 관리대장에 기록한다. **토큰값 자체는 기록하지 않는다.**
6. 최소 90일마다 rotation하고, 오류/유출 의심 시 즉시 revoke 한다.

## 5. 사용자 승인 후 실제 구현에 필요한 값

```text
필수
- CONTACT_EMAIL
- 초기 주제 키워드 및 일일 최대 수집량

권장
- SEMANTIC_SCHOLAR_API_KEY
- GITHUB_TOKEN (fine-grained, read-only)

선택
- OPENALEX_API_KEY
- NCBI_API_KEY
- HF_TOKEN

기관 승인 필요
- IEEE_XPLORE_API_KEY
- ACM 제공 자격증명
```

API key 값은 이 대화에 보내지 말고, 나중에 로컬 `.env` 또는 Windows Credential Manager에 직접 등록한다. 구현 시에는 키가 없어도 arXiv/OpenAlex/Crossref 수집과 전체 파이프라인 검증이 가능하도록 만들 예정이다.
