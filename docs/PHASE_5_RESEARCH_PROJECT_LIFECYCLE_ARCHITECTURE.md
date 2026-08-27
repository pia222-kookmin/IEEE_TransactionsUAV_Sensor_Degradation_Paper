# Phase 5: CrewAI-Aligned Stateful Agent Orchestration Architecture

본 문서는 **CrewAI 워크플로우 체계** 및 **중앙 집중형 `ResearchState` 상태 관리 모델** 기반으로 6대 전문 에이전트 간의 자율 협업 파이프라인을 구축한 아키텍처 및 구현 결과 명세서입니다.

---

## 1. 아키텍처 개요

### 1.1 5단계 순차 연구 워크플로우

```mermaid
flowchart TD
    Start["연구 주제 / 질문 (topic)"] --> Scout["1. Scout Agent\n(arXiv / RAG 문헌 탐색)"]
    Scout -->|"state.papers"| PaperAnalyst["2. Paper Analyst Agent\n(12대 구조 분해 & 5D 평가)"]
    PaperAnalyst -->|"state.selected_papers"| Evidence["3. Evidence Agent\n(주장 추출 & 원문 단락 앵커링)"]
    Evidence -->|"state.evidence"| ResearchAnalyst["4. Research Analyst Agent\n(연구 공백 & 질문 도출)"]
    ResearchAnalyst -->|"state.research_gaps\nstate.research_questions"| Learning["[선택] Learning Agent\n(의사코드 & 재현 청사진)"]
    Learning -->|"state.learning_material"| Reviewer["5. Reviewer Agent\n(학술 품질 감사 & 게이트 판정)"]
    Reviewer -->|"state.review"| Saved["체크포인트 스냅샷 자동 저장\n(data/states/<project_id>.json)"]

    subgraph StateManagement ["ResearchState (중앙 집중형 상태 모델)"]
        StateFields["- project_id\n- topic\n- papers\n- selected_papers\n- evidence\n- research_gaps\n- research_questions\n- learning_material\n- experiment_plan\n- experiment_result\n- review\n- execution_trace"]
    end
    Scout -.-> StateFields
    PaperAnalyst -.-> StateFields
    Evidence -.-> StateFields
    ResearchAnalyst -.-> StateFields
    Learning -.-> StateFields
    Reviewer -.-> StateFields
```

---

## 2. 핵심 구현 컴포넌트

### 2.1 `ResearchState` 상태 모델 (`packages/orchestration/state.py`)
- Pydantic v2 기반 단일 진실 공급원(Single Source of Truth) 데이터 모델.
- 모든 단계의 산출물(`papers`, `selected_papers`, `evidence`, `research_gaps`, `research_questions`, `learning_material`, `experiment_plan`, `experiment_result`, `review`)을 계층적으로 저장.
- `save_checkpoint(base_dir)` 및 `load_checkpoint(filepath)` 메서드로 JSON 영속화 지원.

### 2.2 `StatefulResearchOrchestrator` 파이프라인 (`packages/orchestration/orchestrator.py`)
- 6대 에이전트를 순차적으로 가동하며 상태를 갱신(Mutate)하는 마스터 오케스트레이터.
- 각 단계마다 `log_step`을 호출하여 상세 실행 이력(`execution_trace`) 기록.
- 작업 완료 시 최종 상태를 `data/states/<project_id>.json`에 자동 보관.

### 2.3 CLI 명령어 지원 (`apps/cli/main.py`)
- `python -m apps.cli.main run-stateful-pipeline "<topic>"`: 단 한 줄의 명령어로 전체 상태 기반 자율 연구 워크플로우를 가동하고 결과를 콘솔에 출력.

---

## 3. 터미널 테스트 및 검증 명령어

```powershell
# 1. 상태 오케스트레이션 단위/통합 테스트 실행
pytest tests/test_stateful_orchestration.py -v

# 2. 실시간 상태 기반 다중 에이전트 연구 파이프라인 실행
python -m apps.cli.main run-stateful-pipeline "multi-agent reinforcement learning"

# 3. 저장된 JSON 체크포인트 스냅샷 조회
Get-ChildItem data/states/
```
