# Phase 6: Learning Material Generator (Personal Research Tutor) Architecture

본 문서는 단순한 Research Assistant를 넘어 **개인 맞춤형 연구 튜터(Personal Research Tutor)** 로 진화하기 위한 **Learning Material Generator** 의 공식 아키텍처 설계 및 구현 명세서입니다.

---

## 1. 8단계 교육 분해 파이프라인 (Education Decomposition Pipeline)

```mermaid
flowchart TD
    Paper["대상 논문 (Paper)"] --> Beginner["1. Beginner Explanation\n(직관적 비유 & 입문 눈높이 설명)"]
    Beginner --> Technical["2. Technical Explanation\n(심층 엔지니어링 & 메커니즘 해설)"]
    Technical --> Arch["3. Architecture Explanation\n(시스템 / 모델 다이어그램)"]
    Arch --> Algo["4. Algorithm & Equations\n(핵심 수식 유도 & 단계별 절차)"]
    Algo --> Concepts["5. Important Concepts\n(용어집 Glossary & 선행 지식)"]
    Concepts --> Impl["6. Implementation Guide\n(Python/PyTorch 실행 예제)"]
    Impl --> Practice["7. Practice & Quiz\n(자가진단 퀴즈 & 실습 과제)"]
    Practice --> App["8. Research Application\n(연구 변형, 확장 및 후속 가설)"]
```

---

## 2. 10대 자동 생성 학습 자료 (10 Learning Artifacts)

1. **논문 요약 (Summary)**: 3줄 핵심 요약 및 연구 배경
2. **핵심 개념 (Key Concepts)**: 논문 이해에 필수적인 핵심 개념 정의
3. **용어 설명 (Glossary)**: 특화 용어 및 학술 약어 해설
4. **핵심 수식 (Core Equations)**: 수식 유도 과정 및 변수별 물리적/수학적 의미 해설
5. **Architecture 설명 (Architecture Blueprint)**: 모듈별 상호작용 및 파이프라인 구조
6. **구현 방법 (Implementation Roadmap)**: 환경 구축 및 모듈별 코딩 가이드
7. **Python 예제 (Executable Python Code)**: 바로 실행 가능한 의사코드 및 핵심 클래스 구현체
8. **실습 (Hands-on Practice)**: 파라미터 튜닝 및 가상 데이터셋 실험 실습 과제
9. **Quiz (Concept Quiz)**: 개념 자가진단용 객관식/단답형 문제 및 정답/해설
10. **Review Questions (고찰 질문)**: 한계점과 확장성에 대한 심층 토론 질문

---

## 3. 5단계 학습 레벨 체계 (Learning Levels 1 ~ 5)

| 레벨 | 학습 목표 | 대상 및 제공 자료 |
| :--- | :--- | :--- |
| **Level 1 (개념 이해)** | 초심자 / 비전공자 | 직관적 비유, 10초 요약, 기초 용어 사전, 기초 개념 퀴즈 3문항 |
| **Level 2 (논문 이해)** | 대학원생 / 연구자 | 12요소 분해, 수식 해석, 아키텍처 다이어그램, 심층 고찰 질문 |
| **Level 3 (코드 구현)** | 엔지니어 / 개발자 | Python/PyTorch 클래스 구현 예제, 단위 테스트 작성 실습, 모듈 인터페이스 가이드 |
| **Level 4 (실험 재현)** | 재현 연구자 | 환경 설정, 벤치마크 파이프라인, 하이퍼파라미터 셋업, 트레이닝 루프 실습 |
| **Level 5 (연구 변형)** | 선도 연구자 | 한계점 극복 아이디어, 타 도메인 융합 설계, 새로운 연구 질문 및 후속 가설 |

---

## 4. 컴포넌트 설계

### 4.1 데이터 모델 (`packages/tutor/models.py`)
- `LearningMaterial`: 10대 산출물 통합 Pydantic v2 모델
- `QuizItem`: 객관식/단답형 문제, 선택지, 정답, 상세 해설
- `EquationExplanation`: LaTeX 수식, 변수 정의, 직관적 해석

### 4.2 튜터 생성 엔진 (`packages/tutor/generator.py`)
- `LearningMaterialGenerator`:
  - `generate_material(paper_id: str, level: int = 2) -> LearningMaterial`
  - `generate_full_curriculum(paper_id: str) -> Dict[int, LearningMaterial]`
  - `render_markdown_report(material: LearningMaterial) -> str`
- `HybridLLMRouter` (`gpt-5.6-sol`, `gpt-5.3-codex`, `qwen2.5-coder`) 연동.

### 4.3 CLI 명령어 연동 (`apps/cli/main.py`)
- `python -m apps.cli.main generate-tutor-material <paper_id> --level <1..5>`
- `python -m apps.cli.main run-tutor-quiz <paper_id>`

---

## 5. 검증 계획

1. **단위 테스트**: `pytest tests/test_tutor_generator.py -v`
2. **CLI 수동 검증**: `python -m apps.cli.main generate-tutor-material pap_01a0327a0478_61bd16ce18a5 --level 1..5`
