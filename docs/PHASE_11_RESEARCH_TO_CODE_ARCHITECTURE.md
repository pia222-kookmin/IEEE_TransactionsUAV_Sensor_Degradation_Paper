# Phase 11: Research-to-Code Pipeline Architecture

본 문서는 학술 논문 분석 결과를 실제 실행 가능한 오픈소스 코드베이스로 전환하고, 실행 환경 자동 생성 및 재현성(Reproduction)을 검증하는 **Research-to-Code Pipeline (Phase 11)** 의 공식 아키텍처 명세서입니다.

---

## 1. Research-to-Code 파이프라인 시스템 아키텍처

```mermaid
flowchart TD
    Paper["학술 논문\n(Paper ID / ArXiv / Title)"] 
    --> RD["8.1 Repository Discovery\n(GitHub Search, Official Repo, Star/Commit Ranking)"]
    
    RD --> CA["8.2 Code Analysis\n(Architecture, Dependencies, Model, Dataset, Training, Evaluation)"]
    
    CA --> EG["8.3 Environment Generator\n(environment.yml, requirements.txt, Dockerfile, README.md)"]
    
    EG --> RP["8.4 Reproduction Comparator\n(논문 Claimed Metric VS 우리 환경 Observed Metric 비교)"]
    
    RP --> Out["재현성 검증 보고서 및 실행 패키지\n(data/reproduction/<paper_id>/)"]
```

---

## 2. 4대 핵심 모듈 명세

### 2.1 Repository Discovery (오픈소스 탐색 엔진)
- **탐색 소스**: GitHub Search API, PapersWithCode, 논문 PDF 본문 내 GitHub URL 정규식 추출.
- **분류 체계**: `Official Repository` (원저자 공식 코드) vs `Implementation Repository` (커뮤니티 구현체).
- **품질 필터링**: Star 수, 최근 커밋 일자, 라이선스, PyTorch/TensorFlow 프레임워크 지원 여부 판별.

### 2.2 Code Analysis (코드베이스 6대 심층 분석)
- Python AST 및 정적 코드 분석:
  1. **Architecture**: 디렉터리 구조 및 진입점(`train.py`, `eval.py`) 분석
  2. **Dependencies**: `requirements.txt`, `setup.py` 라이브러리 및 CUDA/Python 버전 추출
  3. **Model**: 핵심 신경망 구조(PyTorch `nn.Module`) 및 레이어 정의 파악
  4. **Dataset**: `torch.utils.data.Dataset` 및 데이터 로더/전처리 파이프라인 파싱
  5. **Training**: 손실 함수(Loss), 옵티마이저, 학습 에폭 및 하이퍼파라미터 추출
  6. **Evaluation**: 평가 루프 및 메트릭(RMSE, F1, mAP, Latency) 수집기 추출

### 2.3 Environment Generator (실행 환경 자동 생성기)
- 감지된 의존성을 바탕으로 격리된 재현 환경 자동 구성 파일 산출:
  - `environment.yml` (Conda 가상환경)
  - `requirements.txt` (PIP 패키지)
  - `Dockerfile` (CUDA 12.x 기반 도커 컨테이너)
  - `README.md` (원클릭 재현 실행 가이드)

### 2.4 Reproduction Comparator (재현 결과 정량 비교기)
- **논문 주장 지표 (Claimed Metrics)**: 논문 12요소 분석 결과에서 추출된 정량 성능.
- **우리 환경 실행 지표 (Observed Metrics)**: 로컬/컨테이너 실행 결과 로그 파싱.
- **오차율 및 재현 판정**: 허용 오차 범위 내 일치 시 `REPRODUCED_SUCCESS` 판정.

---

## 3. CLI 실행 명령어 명세

```powershell
# [1] 전체 Research-to-Code 파이프라인 원클릭 실행
python -m apps.cli.main research-to-code <paper_id> --output-dir data/reproduction/<paper_id>

# [2] 논문 기반 오픈소스 레포지토리 탐색 단독 실행
python -m apps.cli.main discover-repo <paper_id>

# [3] 코드베이스 6대 구조 심층 분석 단독 실행
python -m apps.cli.main analyze-repo <repo_url_or_path>

# [4] 실행 환경 설정 파일(Conda, Dockerfile 등) 자동 생성 단독 실행
python -m apps.cli.main generate-env <repo_url_or_path> --target-dir <target_dir>
```

---

## 4. 사용자 직접 검증 계획 및 테스트 명령어 세트 (Verification Commands)

사용자가 PowerShell 터미널에서 직접 실행하여 각 기능을 검증할 수 있는 명령어 세트입니다.

### 4.1 자동화 단위 테스트 실행
```powershell
pytest tests/test_research_to_code.py -v
```

### 4.2 Research-to-Code 파이프라인 실제 논문 테스트 실행
```powershell
# 89편 배치에서 분석된 핵심 논문에 대해 원클릭 Research-to-Code 실행
python -m apps.cli.main research-to-code pap_s2_073236e43aa0f404b1f2431a41600c947bc32e1f --output-dir data/reproduction/pap_073236e43
```
