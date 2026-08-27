# Phase 7: Research Gap Agent & Idea Ranking Engine Architecture

본 문서는 다수의 논문(Paper A, B, C, D, E)을 교차 비교하여 미개척 연구 공간을 탐색하고, 구체적인 연구 질문(RQ)과 우선순위가 매겨진 연구 아이디어(Ranked Ideas)를 도출하는 **Research Gap Agent** 의 공식 아키텍처 및 구현 명세서입니다.

---

## 1. 4단계 연구 공백 탐색 파이프라인 (Research Gap Pipeline)

```mermaid
flowchart TD
    Papers["다수 논문군 (Papers A, B, C, D, E)"] --> Matrix["1. Cross-Paper Comparison Matrix\n(Problem, Method, Dataset, Arch, Metric, Result, Limitation)"]
    Matrix --> Detection["2. 4-Stage Gap Detection\n(Common Approach -> Known Limitation -> Unexplored Combination -> Research Gap)"]
    Detection --> RQGen["3. Combinatorial Research Question (RQ) Generation\n(RQ1: Can A improve B?, RQ2: A + C, RQ3: D solves E)"]
    RQGen --> Ranking["4. 6-Dimensional Research Idea Ranking\n(Novelty, Feasibility, Impact, Data Availability, Difficulty, Benefit)"]
    Ranking --> FinalPlan["최종 우선순위 연구 제안서 (Ranked Research Proposals)"]
```

---

## 2. 세부 산출물 및 평가 기준 명세

### 2.1 7대 요소 Cross-Paper Comparison Matrix
1. **`Problem`**: 해결 대상 핵심 연구 문제
2. **`Method`**: 제안된 알고리즘/프로토콜/프레임워크
3. **`Dataset`**: 벤치마크 및 검증 데이터셋
4. **`Architecture`**: 모델/시스템 구성 아키텍처
5. **`Metric`**: 성능 측정 평가지표
6. **`Result`**: 달성한 정량적/정성적 성과 수치
7. **`Limitation`**: 논문이 가진 태생적 한계 및 병목

### 2.2 4단계 Gap Detection 체계
- **Step 1 (`Common Approach`)**: 기존 문헌들이 채택하는 공통 접근법 추출
- **Step 2 (`Known Limitation`)**: 기존 접근법들의 공통적인 결함 및 미해결 한계점 규명
- **Step 3 (`Unexplored Combination`)**: 기법 간 미탐색 결합 및 도메인 교차 아이디어 발굴
- **Step 4 (`Research Gap`)**: 학술적 기여도가 높은 핵심 공백 공식화

### 2.3 6대 차원 Research Idea Ranking 가중치
- **`Novelty` (30%)**: 독창성
- **`Feasibility` (20%)**: 1~3개월 내 검증 가능성
- **`Impact` (20%)**: 학술/산업적 파급력
- **`Data Availability` (10%)**: 데이터셋 확보 용이성
- **`Implementation Difficulty` (10% - 역산 페널티)**: 엔지니어링 복잡도
- **`Expected Benefit` (10%)**: 기대 효과 및 개선폭

---

## 3. 컴포넌트 설계

- **`packages/gap_analyzer/models.py`**: 매트릭스, 갭, RQ, 랭킹 Pydantic 모델
- **`packages/gap_analyzer/analyzer.py`**: `ResearchGapAgent` 통합 분석기
- **`packages/gap_analyzer/matrix_builder.py`**: 7대 요소 비교 매트릭스 추출기
- **`packages/gap_analyzer/idea_ranker.py`**: 6차원 가중 랭킹 엔진
- **`apps/cli/main.py`**: `analyze-research-gaps`, `rank-research-ideas` CLI 추가
- **`tests/test_research_gap_agent.py`**: 단위 및 통합 테스트

---

## 4. 검증 계획

```powershell
# 1. 단위 테스트 실행
pytest tests/test_research_gap_agent.py -v

# 2. CLI 연구 공백 및 아이디어 랭킹 분석
python -m apps.cli.main analyze-research-gaps pap_01a0327a0478_61bd16ce18a5
```
