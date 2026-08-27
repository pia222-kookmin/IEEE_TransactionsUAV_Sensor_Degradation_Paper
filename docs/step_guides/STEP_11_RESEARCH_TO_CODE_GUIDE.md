# [Phase 11] Research-to-Code 파이프라인 & 텔레메트리 전처리 (Code & Telemetry)

> **단계 개요**: 사용자가 제공한 실제 비행 컨트롤러(Pixhawk) 텔레메트리 데이터를 정규화하고 물리 기반 센서 결함을 주입하여 벤치마크 데이터셋을 구축하며, 오픈소스 레포 기반 재현 환경(Conda/Docker)을 자동 생성하는 단계입니다.

---

## 1. 11단계의 역할 및 핵심 기능

1. **원천 비행 텔레메트리 수집 및 전처리 (`packages/telemetry/`)**:
   - `Holybro Pixhawk.zip` 아카이브에서 IMU, Attitude, Airspeed, Actuators, GNSS 로그 추출 및 표준 Parquet 포맷 정규화.
2. **물리 법칙 기반 4단계 센서 열화 주입 벤치마크 (Degradation Benchmark)**:
   - `Bias Drift`(바이어스 표류), `Noise Injection`(가우시안 잡음 증폭), `Intermittent Loss`(신호 단속 결함), `Hard Failure`(센서 동결 고장) 주입.
3. **Research-to-Code 재현성 환경 자동화 (`packages/research_to_code/`)**:
   - 선행 논문 레포의 종속성을 파악하여 `Dockerfile`, `environment.yml`, `entrypoint.py` 및 재현성 청사진(`reproduction_blueprint.md`) 자동 생성.

---

## 2. 11단계 실행 명령어

```powershell
# [1] 원천 Pixhawk 비행 로그 압축파일 해제 및 정규화
python -m apps.cli.main ingest-telemetry --zip "Holybro Pixhawk.zip"

# [2] 물리 법칙 기반 4단계 센서 열화 벤치마크 데이터셋 생성
python -m apps.cli.main inject-degradation --dataset holybro_pixhawk_flight_01

# [3] 특정 논문의 오픈소스 기반 코드 재현 환경 생성
python -m apps.cli.main research-to-code pap_s2_073236e43aa0f404b1f2431a41600c947bc32e1f --output-dir data/reproduction/pap_073236
```

---

## 3. 11단계 산출물 명세 및 확인 방법

### 3.1 산출물 파일 경로
- `data/datasets/*.parquet` (정규화된 원천 비행 데이터 및 결함 벤치마크 데이터셋)
- `data/reproduction/<paper_id>/Dockerfile` (도커 빌드 파일)
- `data/reproduction/<paper_id>/environment.yml` (콘다 환경 명세)
- `data/reproduction/<paper_id>/reproduction_blueprint.md` (재현성 마스터 리포트)

### 3.2 산출물 확인 명령어
```powershell
# [1] 생성된 데이터셋 파일 확인
Get-ChildItem data/datasets/

# [2] 생성된 재현 환경 및 청사진 리포트 확인
Get-ChildItem data/reproduction/
Get-Content (Get-ChildItem data/reproduction/*/*.md | Select-Object -Last 1).FullName
```

---

## 4. 다음 단계 연계 (Phase 12로의 전환)
- 완성된 벤치마크 데이터셋은 **Phase 12 (Autonomous Experiment Agent)** 로 전달되어 멀티 모델 PyTorch 학습 및 벤치마크 평가를 가동합니다.
