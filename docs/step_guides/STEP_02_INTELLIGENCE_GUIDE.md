# [Phase 2] 논문 심층 독해 & 12요소 학술 구조 분해 (Paper Intelligence Engine)

> **단계 개요**: 1단계에서 수집된 학술 논문 및 PDF 원본을 AI가 읽고 12대 핵심 연구 구조(Problem, Method, Dataset 등)로 분해하며, 3단계 요약(10초/5분/30분)과 5차원 엄밀한 학술 평가(Novelty, Rigor 등)를 수행하는 단계입니다.

---

## 1. 2단계의 역할 및 핵심 기능

1. **PDF 텍스트 및 레이아웃 파싱 (PDF Processing)**:
   - 2단(Two-column) 학술 논문 레이아웃 보정 및 텍스트 추출 (`PyMuPDF`).
   - 정규식 및 타이포그래피 휴리스틱 기반 섹션 자동 분할 (`Abstract`, `Introduction`, `Methodology`, `Experiments`, `Results`, `Limitations`, `Conclusion`).
   - 표(`Table`) 및 그림(`Figure`) 캡션 메타데이터 추출.

2. **12대 핵심 학술 구조 분해 (12-Factor Scientific Structure)**:
   - `Problem`: 해결하려는 핵심 연구 문제
   - `Motivation`: 연구 동기 및 기존 접근의 한계
   - `Method`: 제안 방법론의 핵심 수학적/알고리즘적 아이디어
   - `Architecture`: 모델/시스템 파이프라인 구조
   - `Dataset`: 사용된 벤치마크 및 데이터셋
   - `Experiment`: 실험 설계 및 평가 환경
   - `Baseline`: 비교 대상 베이스라인 알고리즘
   - `Metric`: 정량적 평가 지표 (Accuracy, RMSE, Latency 등)
   - `Result`: 주요 실험 결과 수치
   - `Contribution`: 주요 기여점 (1~3개)
   - `Limitation`: 연구의 한계점 및 전제 가정
   - `Future Work`: 제안된 향후 연구 방향

3. **3단계 다계층 요약 (Multi-Tier Summary)**:
   - **10초 요약 (10s TL;DR)**: 핵심 기여 및 문제 해결 1~2줄 요약 (로컬 LLM 비용 0원)
   - **5분 요약 (5m Executive Summary)**: 문제 정의, 제안 기여, 주요 결과, 한계점 요약
   - **30분 심층 분석 (30m Deep Analysis)**: 수식/알고리즘 분해, 베이스라인 비교표, 비판적 고찰

4. **5개 차원 학술 평가 (5-Dimensional Evaluation)**:
   - `Relevance Score` (주제 적합성)
   - `Novelty Score` (신규성 및 독창성)
   - `Technical Score` (수학적/실험적 엄밀성)
   - `Implementation Score` (구현 용이성/재현 가능성)
   - `Research Impact Score` (학술적/산업적 파급 효과)
   - **종합 점수 (`Overall Score`)** 및 강점/약점 도출.

5. **하이브리드 LLM 라우팅 (Hybrid LLM Router)**:
   - **Tier 1 (로컬 Ollama / Qwen2.5)**: 10초 요약, 섹션 추출, 키워드 정제 (비용 0원 고속 처리)
   - **Tier 2 (OpenAI GPT-5.6 / GPT-4o)**: 30분 심층 분석, 5차원 학술 평가 등 고난이도 추론

---

## 2. 2단계 실행 명령어

터미널(PowerShell)에서 아래 명령어를 실행하여 2단계를 검증 및 실행합니다:

### 2.1 LLM 연동 상태 점검
```powershell
python -m apps.cli.main llm-status
```

### 2.2 보유 논문 목록 확인 (분석 대상 paper_id 확인)
```powershell
python -m apps.cli.main list-papers
```

### 2.3 특정 논문 12요소 심층 독해 및 종합 분석 실행
```powershell
# [기본 문법]
python -m apps.cli.main analyze-paper <paper_id>

# [실제 예시]
python -m apps.cli.main analyze-paper pap_s2_073236e43aa0f404b1f2431a41600c947bc32e1f
```

### 2.4 요약 계층별 단독 출력
```powershell
# 10초 요약
python -m apps.cli.main summarize-paper <paper_id> 10s

# 5분 요약
python -m apps.cli.main summarize-paper <paper_id> 5m

# 30분 심층 분석
python -m apps.cli.main summarize-paper <paper_id> 30m
```

### 2.5 5대 차원 평가 점수 단독 출력
```powershell
python -m apps.cli.main evaluate-paper <paper_id>
```

---

## 3. 2단계 산출물 명세 및 확인 방법

2단계 실행 결과는 메모리 및 관계형 데이터베이스(`data/research_harness.db`)에 영구 저장되며 터미널 보고서로 출력됩니다.

### 3.1 산출물 저장 위치
- **SQLite 메타데이터 DB**: `data/research_harness.db` (12요소 구조화 데이터 및 요약문 저장)
- **증거 앵커링 스토어**: `data/evidence_store.json` (원문 단락 1:1 매핑)

### 3.2 산출물 확인 명령어

```powershell
# [1] SQLite DB 내 12요소 구조화 데이터 저장 여부 조회
python -c "import sqlite3; conn = sqlite3.connect('data/research_harness.db'); c = conn.cursor(); print(c.execute('SELECT paper_id, title FROM papers LIMIT 5').fetchall())"

# [2] CLI 터미널 출력으로 12요소 분해 및 5대 평가 종합 보고서 확인
python -m apps.cli.main analyze-paper pap_s2_073236e43aa0f404b1f2431a41600c947bc32e1f
```

---

## 4. 산출물 출력 구조 예시

`analyze-paper` 실행 시 터미널에 다음과 같은 표준 구조화 리포트가 출력됩니다:

```text
======================================================================
  PAPER INTELLIGENCE REPORT: [논문 제목]
  ID: [논문 ID]
======================================================================

[1] 10-SECOND TL;DR:
  (1~2줄 핵심 기여 및 문제 해결 요약)

[2] 12-FACTOR SCIENTIFIC STRUCTURE:
  - Problem:       핵심 연구 문제
  - Motivation:    연구 동기
  - Method:        제안 방법론
  - Architecture:  파이프라인 아키텍처
  - Datasets:      사용 데이터셋
  - Baselines:     비교 베이스라인
  - Metrics:       평가 지표 (RMSE, Accuracy 등)
  - Result:        핵심 실험 결과
  - Contributions: 주요 기여점
  - Limitations:   한계점
  - Future Work:   향후 연구 방향

[3] 5-DIMENSIONAL EVALUATION (Overall: 86.4/100):
  - Relevance:       92.0/100 | 연구 주제 적합성 근거...
  - Novelty:         84.0/100 | 독창성 평가 근거...
  - Technical Rigor: 88.0/100 | 수학적/실험적 엄밀성 근거...
  - Implementation:  82.0/100 | 오픈소스/재현 가능성 근거...
  - Research Impact: 86.0/100 | 학술적/산업적 파급 효과 근거...
```

---

## 5. 다음 단계 연계 (Phase 3으로의 전환)

- 2단계에서 분해된 12요소와 수식/증거 텍스트는 **Phase 3 (4대 계층 장기 기억 & 증거 앵커링)** 의 입력 데이터로 전달되어 벡터 DB 임베딩, 지식 그래프 구축 및 증거 앵커링 스토어에 동기화됩니다.
