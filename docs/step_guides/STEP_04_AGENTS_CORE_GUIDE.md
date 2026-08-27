# [Phase 4] 6대 자율 연구 에이전트 (Multi-Agent Research Core)

> **단계 개요**: 연구의 전 과정을 6대 전문 역할을 가진 AI 에이전트(Scout, Paper Analyst, Evidence, Research Analyst, Learning, Reviewer)로 분담하여 협업 연구를 자율 수행하는 단계입니다.

---

## 1. 4단계의 역할 및 6대 에이전트 명세

1. **Scout Agent (`packages/agents/scout.py`)**:
   - 연구 주제 기반 학술 문헌 탐색 및 오픈소스 GitHub 저장소 검색.
2. **Paper Analyst Agent (`packages/agents/analyst.py`)**:
   - 논문 12요소 분해, 핵심 수식 및 아키텍처 파악, 비판적 독해.
3. **Evidence Agent (`packages/agents/evidence.py`)**:
   - 논문 주장과 원문 페이지/단락 간의 1:1 증거 접지(Grounding) 및 팩트체크.
4. **Research Analyst Agent (`packages/agents/research_analyst.py`)**:
   - 기존 연구들의 공통 한계점 분석, 연구 공백(Gap) 도출 및 신규 RQ 수립.
5. **Learning Agent (`packages/agents/learning.py`)**:
   - 연구자 수준별 맞춤형 교육 자료 및 PyTorch 예제 코드 생성.
6. **Reviewer Agent (`packages/agents/reviewer.py`)**:
   - 생성된 가설, 코드, 논문의 논리적/수학적 무결성 및 IEEE 기준 엄밀성 검증.

---

## 2. 4단계 실행 및 검증 명령어

```powershell
# 6대 에이전트 자율 협업 단위 테스트 실행
pytest tests/test_agents.py -v
```

---

## 3. 4단계 산출물 명세 및 확인 방법

### 3.1 산출물 파일 경로
- `logs/research_audit.log` (에이전트별 작업, 상태 전이, 추론 트랜잭션 감사 로그)
- `logs/llm_calls.log` (에이전트가 호출한 LLM 모델명, 프롬프트, 레이턴시 기록)

### 3.2 산출물 확인 명령어
```powershell
# [1] 에이전트 협업 감사 로그 실시간 확인
Get-Content logs/research_audit.log -Tail 30

# [2] 에이전트의 LLM 모델 호출 내역 확인
Get-Content logs/llm_calls.log -Tail 20
```

---

## 4. 다음 단계 연계 (Phase 5로의 전환)
- 6대 에이전트의 협업 흐름은 **Phase 5 (상태 기반 다중 에이전트 오케스트레이션)** 에서 `ResearchState` 중앙 상태 엔진을 통해 체계적으로 조율됩니다.
