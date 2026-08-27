# [Phase 5] 상태 기반 다중 에이전트 오케스트레이션 (ResearchState Engine)

> **단계 개요**: 6대 에이전트 간의 작업 흐름(순차/계층 워크플로우)을 통제하고, 연구 프로젝트의 전 수명주기(State)를 불변 JSON 체크포인트로 실시간 영속화하는 단계입니다.

---

## 1. 5단계의 역할 및 핵심 기능

1. **중앙 상태 관리 (`ResearchState`)**:
   - `packages/orchestration/state.py` 모듈이 현재 연구 단계, 수집된 논문 목록, 추출된 공백, 생성된 가설 및 실험 결과를 단일 상태 객체로 유지.
2. **CrewAI 기반 워크플로우 통제**:
   - Scout $\rightarrow$ Paper Analyst $\rightarrow$ Evidence $\rightarrow$ Research Analyst $\rightarrow$ Reviewer 순서로 에이전트 간 산출물을 안전하게 인계.
3. **불변 JSON 체크포인트 자동 영속화**:
   - 에이전트의 상태 전이가 일어날 때마다 `data/states/state_<timestamp>.json`에 스냅샷을 자동 저장하여 중단 시에도 복구(Resume) 가능.

---

## 2. 5단계 실행 명령어

```powershell
# 상태 기반 5대 에이전트 라이프사이클 파이프라인 가동
python -m apps.cli.main run-stateful-pipeline "UAV fault-tolerant navigation"
```

---

## 3. 5단계 산출물 명세 및 확인 방법

### 3.1 산출물 파일 경로
- `data/states/state_<timestamp>.json` (프로젝트 수명주기 체크포인트)

### 3.2 산출물 확인 명령어
```powershell
# [1] 생성된 상태 파일 목록 확인
Get-ChildItem data/states/

# [2] 가장 최근 상태 파일 내용 확인
Get-Content (Get-ChildItem data/states/*.json | Select-Object -Last 1).FullName
```

---

## 4. 다음 단계 연계 (Phase 6, 7로의 전환)
- 저장된 `ResearchState`는 **Phase 6 (개인 연구 튜터)** 와 **Phase 7 (연구 공백 탐색 & 랭킹)** 으로 전달되어 논문 교육 자료 생성 및 1위 연구 제안서 도출에 사용됩니다.
