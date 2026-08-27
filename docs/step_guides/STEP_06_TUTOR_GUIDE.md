# [Phase 6] 개인 연구 튜터 & 교육 패키지 (Personal Research Tutor)

> **단계 개요**: 논문의 고난도 학술 내용을 8단계 교육 분해 기법을 통해 연구자 맞춤형 강의록과 자가진단 퀴즈, 즉시 실행 가능한 PyTorch 예제 코드로 변환하는 단계입니다.

---

## 1. 6단계의 역할 및 핵심 기능

1. **8단계 교육 분해 프로세스**:
   - `1단계: 입문자 눈높이 비유` $\rightarrow$ `2단계: 고수준 개념도` $\rightarrow$ `3단계: 기술 심층 분석` $\rightarrow$ `4단계: 핵심 수학적/수식 분해` $\rightarrow$ `5단계: 아키텍처 다이어그램` $\rightarrow$ `6단계: 알고리즘 의사코드` $\rightarrow$ `7단계: 실행 가능한 PyTorch 코드` $\rightarrow$ `8단계: 자가진단 퀴즈 및 연구 확장 과제`
2. **5단계 난이도 스케일링**:
   - **Level 1 (개념 이해)**: 직관적 비유와 개요 중심
   - **Level 2 (구조 파악)**: 시스템 파이프라인 및 모듈 상세
   - **Level 3 (코드 구현)**: PyTorch 기반 실제 학습/추론 구현 코드
   - **Level 4 (수학/이론 심화)**: 손실 함수, 수렴성 증명 등 수식 유도
   - **Level 5 (연구 변형/확장)**: 연구 한계점 극복을 위한 새로운 변형 모델 제안

---

## 2. 6단계 실행 명령어

```powershell
# [1] Level 3 (실행 가능한 PyTorch 실습 코드 포함) 튜터 자료 생성
python -m apps.cli.main generate-tutor-material pap_s2_073236e43aa0f404b1f2431a41600c947bc32e1f --level 3

# [2] Level 1 (입문자 개념 이해) 튜터 자료 생성
python -m apps.cli.main generate-tutor-material pap_s2_073236e43aa0f404b1f2431a41600c947bc32e1f --level 1
```

---

## 3. 6단계 산출물 명세 및 확인 방법

### 3.1 산출물 파일 경로
- `data/tutor/tutor_<paper_id>_level<N>.md` (마크다운 맞춤 강의록)

### 3.2 산출물 확인 명령어
```powershell
# [1] 생성된 튜터 강의록 파일 목록 확인
Get-ChildItem data/tutor/

# [2] 가장 최근에 생성된 튜터 강의록 출력
Get-Content (Get-ChildItem data/tutor/*.md | Select-Object -Last 1).FullName
```

---

## 4. 다음 단계 연계 (Phase 7로의 전환)
- 논문 이해와 학습이 완료된 후, 연구자는 **Phase 7 (연구 공백 탐색 & 6차원 랭킹)** 으로 이동하여 새로운 아이디어를 발굴하고 최상위 연구 제안서를 도출합니다.
