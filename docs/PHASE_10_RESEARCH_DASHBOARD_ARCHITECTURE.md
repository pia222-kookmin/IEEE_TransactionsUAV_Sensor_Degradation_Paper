# Phase 10: Interactive AI Research Dashboard (Web UI) Architecture

본 문서는 Phase 1부터 Phase 9까지 축적된 대규모 논문 데이터베이스, 지식 그래프, 연구 공백 분석 결과 및 실험 지표를 시각적으로 탐색하고 제어할 수 있는 **Interactive AI Research Dashboard (Web UI)** 의 공식 아키텍처 명세서입니다.

---

## 1. 대시보드 시스템 아키텍처

```mermaid
flowchart TD
    User["연구자 (웹 브라우저)"] 
    --> WebUI["프리미엄 반응형 Web UI\n(Vanilla CSS/JS, D3.js 지식그래프, Chart.js)"]
    
    WebUI --> API["FastAPI Dashboard Server\n(apps/dashboard/server.py : 포트 8000)"]
    
    API --> D1["1. /api/overview\n(논문 통계, 트렌드, 4대 Gap, 1위 제안서 KPI)"]
    API --> D2["2. /api/papers\n(다차원 필터링: 분야, 연도, Impact, Relevance)"]
    API --> D3["3. /api/graph\n(Paper ↔ Method ↔ Dataset ↔ Gap ↔ Experiment 노드/엣지)"]
    API --> D4["4. /api/experiments\n(Running, Completed, Failed 및 최적 지표)"]
    
    D1 & D2 --> DB["SQLite (data/research_harness.db)"]
    D3 --> KG["Knowledge Graph (data/knowledge_graph.json)"]
    D4 --> Batch["Batch Runs & Experiments (data/batch_runs/)"]
```

---

## 2. 4대 핵심 대시보드 뷰 (Views)

### 2.1 Research Overview (연구 종합 대시보드)
- **KPI 메트릭 카드**: 총 수집 논문 수, Tier 1 심층 독해 수, 발견된 연구 공백(Gap) 수, 최상위 제안서 점수.
- **연구 트렌드 & 연도별 분포 차트**: 연도별 논문 수 및 핵심 토픽 비중 차트.
- **Top 1위 연구 제안서 하이라이트 배너**: 제목, 가설, 6차원 점수(Novelty, Feasibility, Impact 등) 레이더 시각화.

### 2.2 Paper Explorer (지능형 논문 탐색기)
- **실시간 검색 & 다차원 필터**: 키워드 검색, 분야(UAV, Sensor Fusion), 연도, Tier 분류 필터.
- **논문 카드 & 상세 모달**: 12대 요소 및 3단 요약 즉시 열람.

### 2.3 Interactive Research Graph (대화형 지식 그래프)
- **D3.js 기반 인터랙티브 그래프**:
  - 노드 유형: `Paper`, `Method`, `Dataset`, `Research Gap`, `Experiment`.
  - 줌 인/아웃, 드래그, 노드 클릭 시 연관 관계망 하이라이트.

### 2.4 Experiment Dashboard (실험 모니터링)
- **실험 상태 카드**: Running, Completed, Failed 카운트.
- **Best Result 지표 테이블**: F1 Score, RMSE, Latency 등 최고 성능 벤치마크 모델 시각화.

---

## 3. 컴포넌트 구성

- `apps/dashboard/server.py`: FastAPI 백엔드 API 서버
- `apps/dashboard/static/index.html`: 대시보드 프론트엔드 HTML
- `apps/dashboard/static/styles.css`: 글래스모피즘 다크모드 CSS
- `apps/dashboard/static/app.js`: 대화형 D3.js 그래프 및 Chart.js UI 로직
- `tests/test_dashboard_api.py`: REST API 단위 테스트

---

## 4. CLI 실행 명령어 명세

```powershell
# 대시보드 웹 서버 기동 (기본 포트 8000)
python -m apps.cli.main run-dashboard --port 8000
```

---

## 5. 사용자 직접 검증 계획 및 테스트 명령어 세트 (Verification Commands)

사용자가 PowerShell 터미널에서 직접 실행하여 각 기능을 검증할 수 있는 명령어 세트입니다.

### 5.1 자동화 API 단위 테스트 실행
```powershell
pytest tests/test_dashboard_api.py -v
```

### 5.2 대시보드 웹 서버 실행 및 브라우저 확인
```powershell
# [1] 대시보드 서버 기동
python -m apps.cli.main run-dashboard --port 8000

# [2] 웹 브라우저에서 아래 주소 접속
http://localhost:8000
```
