# Phase 4: Multi-Agent Research Core Architecture Specification

## 1. 개요 및 목적 (Overview & Goals)
Phase 4는 수집(Phase 1), 인텔리전스 분석(Phase 2), 4대 장기 기억/RAG(Phase 3) 계층을 기반으로, 6개의 특화된 자율 AI 연구 에이전트(Multi-Agent Research Core)를 구축하고 이들의 협력 워크플로우를 오케스트레이션합니다.

---

## 2. 6대 전문 연구 에이전트 설계 (`packages/agents/`)

```
                          ┌───────────────────────────────┐
                          │  Research Agent Orchestrator  │
                          │   (Workflow Coordinator)      │
                          └───────────────┬───────────────┘
                                          │
       ┌───────────────┬──────────────────┼──────────────────┬────────────────┬───────────────┐
       ▼               ▼                  ▼                  ▼                ▼               ▼
┌──────────────┐┌──────────────┐   ┌──────────────┐   ┌──────────────┐ ┌──────────────┐┌──────────────┐
│  4.1 Scout   ││ 4.2 Paper    │   │ 4.3 Evidence │   │ 4.4 Research │ │ 4.5 Learning ││ 4.6 Reviewer │
│    Agent     ││   Analyst    │   │    Agent     │   │   Analyst    │ │    Agent     ││    Agent     │
└──────┬───────┘└──────┬───────┘   └──────┬───────┘   └──────┬───────┘ └──────┬───────┘└──────┬───────┘
       │               │                  │                  │                │               │
       ▼               ▼                  ▼                  ▼                ▼               ▼
[Ingestion Core] [Intelligence]    [Evidence Store]   [Cross-Paper/KG] [Tutorial/Code] [Hallucination/QA]
```

### 4.1 Scout Agent (`packages/agents/scout/`)
- **역할**: 학술 생태계 탐색 및 최신 연구 트렌드 탐지
- **기능**:
  - 최신 논문 탐색 (arXiv, OpenAlex, Semantic Scholar 등 7개 소스 연동)
  - 최신 기술/오픈소스 저장소 탐색 (GitHub, HuggingFace 연동)
  - 관심 연구 분야(Research Topic) 기반 관련 선행 연구 검색 및 큐레이션

### 4.2 Paper Analyst Agent (`packages/agents/paper_analyst/`)
- **역할**: 개별 논문 정밀 독해 및 구조적 분해
- **기능**:
  - 전문(Full-Text) 독해 및 12대 과학적 구조 요소(Problem, Method, Experiment, Result 등) 추출
  - 제안 방법론의 아키텍처 및 알고리즘 분해
  - 베이스라인 대비 실험 결과 및 성능 분석
  - 논문의 핵심 장점(Strengths) 및 한계점(Limitations) 객관적 도출

### 4.3 Evidence Agent (`packages/agents/evidence/`)
- **역할**: 과학적 주장(Claim)과 원문 근거(Evidence) 추출 및 연결
- **기능**:
  - 핵심 가설 및 결론 주장 추출
  - 원문 페이지, 섹션, 표(Table), 그림(Figure) 단위 근거 인용구(EvidenceSpan) 접지
  - 인용망(Citation Graph) 및 방법론 계보(Method Lineage) Knowledge Graph 연결

### 4.4 Research Analyst Agent (`packages/agents/research_analyst/`)
- **역할**: 다수 논문 간 교차 비교 및 연구 공백(Research Gap) 발견
- **기능**:
  - 다수 논문 간 방법론/벤치마크/성능 비교 매트릭스 생성
  - 시간적 연구 흐름 및 트렌드(Trend) 분석
  - 현 연구들의 공통 한계점 및 미해결 연구 공백(Research Gap) 도출

### 4.5 Learning Agent (`packages/agents/learning/`)
- **역할**: 연구자 및 개발자를 위한 학습 자료 및 재현 가이드 생성
- **기능**:
  - 초심자용 개념 설명 및 배경 지식 튜토리얼(Tutorial) 작성
  - 핵심 알고리즘 수학적 해설 및 의사코드(Pseudocode) 생성
  - 오픈소스 기반 단계별 구현 및 실험 재현 가이드(Implementation & Reproduction Guide) 제공

### 4.6 Reviewer Agent (`packages/agents/reviewer/`)
- **역할**: 분석 결과 무결성 검증 및 품질 게이트키퍼
- **기능**:
  - LLM 생성물의 허위 사실(Hallucination) 및 원문 불일치 검증
  - 인용된 논문 및 데이터셋 출처 유효성 검사
  - 논리적 비약(Logical Fallacy) 및 추론 오류 검사
  - 최종 분석 보고서의 품질 등급 판정(Approved / Needs Revision / Rejected)

---

## 3. 에이전트 협력 오케스트레이터 (`packages/agents/coordinator.py`)

- **4대 협력 파이프라인**:
  1. `Topic Discovery Pipeline`: Scout $\rightarrow$ Paper Analyst $\rightarrow$ Research Analyst $\rightarrow$ Reviewer
  2. `Deep Paper Dive Pipeline`: Scout $\rightarrow$ Paper Analyst $\rightarrow$ Evidence $\rightarrow$ Learning $\rightarrow$ Reviewer
  3. `Comparative Synthesis Pipeline`: Research Analyst $\rightarrow$ Evidence $\rightarrow$ Reviewer
  4. `Reproduction Blueprint Pipeline`: Paper Analyst $\rightarrow$ Learning $\rightarrow$ Reviewer

---

## 4. 검증 계획 및 CLI 인터페이스 (Verification Plan & CLI)
1. **단위 및 통합 테스트**: `tests/test_agents.py`
2. **CLI 인터페이스**:
   - `python -m apps.cli.main run-scout "<topic>"`
   - `python -m apps.cli.main run-research-pipeline "<pipeline_name>" [args]`
   - `python -m apps.cli.main generate-learning-guide <paper_id>`
   - `python -m apps.cli.main review-paper-analysis <paper_id>`

---

## 5. 구현 결과 및 검증 가이드 (Implementation Walkthrough & Verification Guide)

### 5.1 구현 완료된 모듈
1. **Base Agent Framework** ([packages/agents/base.py](file:///d:/16.자동화/packages/agents/base.py)): 공통 실행 스텝 로깅, LLM 라우터 연동, 메모리 저장소 접근 표준화
2. **Scout Agent** ([packages/agents/scout/scout_agent.py](file:///d:/16.자동화/packages/agents/scout/scout_agent.py)): 메모리 및 외부 수집기 기반 논문/기술 동향 탐색
3. **Paper Analyst Agent** ([packages/agents/paper_analyst/paper_analyst_agent.py](file:///d:/16.자동화/packages/agents/paper_analyst/paper_analyst_agent.py)): 12대 과학적 구조 요소, 3단계 요약, 5차원 논문 정량 평가
4. **Evidence Agent** ([packages/agents/evidence/evidence_agent.py](file:///d:/16.자동화/packages/agents/evidence/evidence_agent.py)): 핵심 주장 추출 및 원문 단락/페이지/표 단위 Evidence Store 접지
5. **Research Analyst Agent** ([packages/agents/research_analyst/research_analyst_agent.py](file:///d:/16.자동화/packages/agents/research_analyst/research_analyst_agent.py)): 다수 논문 간 교차 비교 및 연구 공백(Research Gap) 분석
6. **Learning Agent** ([packages/agents/learning/learning_agent.py](file:///d:/16.자동화/packages/agents/learning/learning_agent.py)): 마스터클래스 튜토리얼, 수식 해설, Python 의사코드 및 재현 가이드
7. **Reviewer Agent** ([packages/agents/reviewer/reviewer_agent.py](file:///d:/16.자동화/packages/agents/reviewer/reviewer_agent.py)): 허위 사실(Hallucination), 인용 출처 검증, 품질 등급 판정 (Quality Gate)
8. **Research Agent Orchestrator** ([packages/agents/coordinator.py](file:///d:/16.자동화/packages/agents/coordinator.py)): `deep_paper_dive`, `topic_discovery` 멀티 에이전트 협업 파이프라인
9. **CLI 명령어 확장** ([apps/cli/main.py](file:///d:/16.자동화/apps/cli/main.py)): `run-scout`, `generate-learning-guide`, `review-paper-analysis`, `run-research-pipeline`
10. **테스트 스위트** ([tests/test_agents.py](file:///d:/16.자동화/tests/test_agents.py)): 6대 에이전트 및 오케스트레이션 파이프라인 통합 테스트

### 5.2 사용자 직접 테스트 실행 명령어
```powershell
# 1. Multi-Agent 코어 단위 및 통합 테스트 실행
pytest tests/test_agents.py -v

# 2. Scout Agent 논문 및 기술 탐색 CLI
python -m apps.cli.main run-scout "multi-agent reinforcement learning" --limit 2

# 3. Learning Agent 학습 튜토리얼 및 재현 가이드 생성 CLI
python -m apps.cli.main generate-learning-guide pap_01a0327a0478_61bd16ce18a5

# 4. Reviewer Agent 논문 분석 결과 무결성 및 허위사실 감사 CLI
python -m apps.cli.main review-paper-analysis pap_01a0327a0478_61bd16ce18a5

# 5. Full Multi-Agent Deep Dive 파이프라인 협력 실행 CLI
python -m apps.cli.main run-research-pipeline deep_dive pap_01a0327a0478_61bd16ce18a5
```

