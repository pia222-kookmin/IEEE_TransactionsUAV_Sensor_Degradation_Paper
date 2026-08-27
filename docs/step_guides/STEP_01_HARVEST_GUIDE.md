# [Phase 1] 지능형 쿼리 확장 및 다중 학술 문헌 전수 수집 (Context Harvester)

> **단계 개요**: 사용자가 입력한 자연어 연구 주제와 보유 데이터 특성을 바탕으로 4개 트랙 쿼리를 확장하고, 다중 학술 소스에서 문헌을 전수 수집 및 무손실 중복 제거하여 최적의 논문 코퍼스를 구축하는 단계입니다.

---

## 1. 1단계의 역할 및 핵심 기능

1. **4개 트랙 지능형 쿼리 자동 확장 (Multi-Perspective Query Expansion)**:
   - **주제 쿼리 (Topic Queries)**: 주제어의 동의어, 유의어, 도메인 키워드 자동 확장 (예: `sensor degradation`, `sensor fault`, `UAV navigation`)
   - **데이터 쿼리 (Data Queries)**: 보유 데이터의 특성 및 모달리티 반영 (예: `IMU telemetry`, `accelerometer`, `flight logs`)
   - **베이스라인 쿼리 (Baseline Queries)**: 기존 비교 알고리즘 및 벤치마크 탐색 (예: `EKF`, `UKF`, `fault-tolerant state estimation`)
   - **저널 쿼리 (Venue Queries)**: 목표 저널(IEEE Transactions 등) 맞춤형 타겟 쿼리 생성
2. **다중 학술 소스 통합 수집 (Multi-Source Harvesting)**:
   - arXiv, Semantic Scholar, OpenAlex, Crossref 등 7대 글로벌 학술 채널과 로컬 RAG 지식베이스에서 동시 수집.
3. **100% 무손실 중복 제거 (Lossless Deduplication)**:
   - DOI 일치 여부 및 SimHash(텍스트 유사도 알고리즘) 기반으로 이종 소스 간 중복 수집 논문 완벽 병합.
4. **IEEE Fit 적합도 스코어링 & 랭킹**:
   - 연구 주제 부합도(Topic Alignment), 데이터 적합도(Data Fit), 저널 위상(Venue Prestige)을 가중 합산하여 100점 만점 기준 순위 정렬.

---

## 2. 1단계 실행 명령어

터미널(PowerShell)에서 아래 명령어를 실행하여 1단계를 단독 가동합니다:

```powershell
python -m apps.cli.main harvest-papers `
    --topic "sensor degradation, UAV navigation" `
    --data "IMU telemetry" `
    --limit 10
```

### 주요 파라미터 설명:
- `--topic`: 연구하고자 하는 핵심 자연어 주제 (문장 또는 키워드)
- `--data`: 연구자가 보유한 데이터의 특성 (모달리티, 센서 종류 등)
- `--limit`: 최종 선별 및 랭킹할 상위 논문 편수 (기본값: 10)

---

## 3. 1단계 산출물 명세 및 확인 방법

1단계 실행 완료 시 `data/harvest/` 디렉토리에 마크다운 형식의 수집 보고서가 생성됩니다.

### 3.1 산출물 파일 경로
- **보고서 파일**: `data/harvest/harv_<해시ID>.md` (예: `data/harvest/harv_966b24c879.md`)

### 3.2 산출물 확인 명령어

```powershell
# [1] 생성된 수집 보고서 목록 확인
Get-ChildItem data/harvest/

# [2] 가장 최근에 생성된 보고서 내용 출력
Get-Content (Get-ChildItem data/harvest/*.md | Select-Object -Last 1).FullName
```

---

## 4. 산출물 보고서 세부 구조 분석

생성된 마크다운 보고서(`harv_<해시ID>.md`)는 다음과 같은 3대 섹션으로 구성됩니다:

```markdown
# Context-Aware Literature Harvesting Report (IEEE Aligned)
> Harvest ID: harv_966b24c879 | Target Venue: IEEE Transactions

## [1] User Research & Data Profile Input
- Research Topic: 사용자가 입력한 연구 주제
- Data Characteristics: 사용자가 입력한 보유 데이터 특성
- Domain Constraints: 도메인 제약 조건

## [2] Multi-Perspective Query Expansion
- Topic Queries: 시스템이 생성한 주제 확장 불리언 쿼리
- Data Queries: 데이터 특성 반영 불리언 쿼리
- Baseline Queries: 비교군/베이스라인 모델 탐색 쿼리
- Venue Queries: IEEE 저널 타겟팅 쿼리

## [3] Curated Research Corpus (Top N Papers Selected)
- Total Raw Collected: 전수 수집된 전체 원시 논문 수
- Duplicates Merged: 중복 제거 및 병합된 논문 수
- 코퍼스 표 (Rank, Score, Title & Source, Venue, Fit Rationale)
```

---

## 5. 다음 단계 연계 (Phase 2로의 전환)

- 1단계에서 선별된 상위 논문 코퍼스는 **Phase 2 (논문 심층 독해 & 12요소 분해)** 의 입력 데이터로 전달되어 논문 구조화 및 3단 요약에 활용됩니다.
