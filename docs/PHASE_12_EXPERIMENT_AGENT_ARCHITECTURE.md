# Phase 12: Autonomous Experiment Agent Architecture

본 문서는 연구 질문(RQ)과 가설로부터 실험 계획을 자동 수립하고, 실제 GPU/PyTorch 환경에서 학습 및 평가를 실행하며, 파라미터와 메트릭을 추적·기록하는 **Autonomous Experiment Agent (Phase 12)** 의 공식 아키텍처 명세서입니다.

---

## 1. Experiment Agent 시스템 아키텍처

```mermaid
flowchart TD
    RQ["연구 질문(RQ) & 핵심 가설\n(Phase 7 랭킹 1위 제안서)"] 
    --> EP["9.1 Experiment Planner\n(가설 -> 베이스라인/SOTA 모델 -> 텔레메트리 데이터셋 -> 평가 지표 설계)"]
    
    EP --> EE["9.2 Experiment Executor\n(GPU 감지 -> PyTorch 학습 루프 -> 체크포인트 저장 -> 검증 평가)"]
    
    EE --> ET["9.3 Experiment Tracker (MLflow 호환)\n(experiment_id, params, metrics, GPU, runtime, artifact 영구 기록)"]
    
    ET --> DB["실험 데이터베이스 & 리포트\n(data/experiments/ & data/research_harness.db)"]
```

---

## 2. 3대 핵심 모듈 명세

### 2.1 Experiment Planner (실험 자동 설계기)
- **가설 수립 (Hypothesis Formulation)**: 1위 연구 제안서로부터 정량적 검증 가설 도출.
- **모델군 설계 (Model Suite)**: 베이스라인(Standard EKF, LSTM) 및 제안 모델(Causal-Factor-FusionNet) 구성.
- **데이터셋 & 메트릭 매핑**: 실제 비행 텔레메트리 결함 데이터셋 연결 및 RMSE, F1, Latency 지표 설정.

### 2.2 Experiment Executor (실험 실행 엔진)
- **하드웨어 감지**: CUDA GPU / CPU 디바이스 자동 할당.
- **학습 & 검증 루프**: PyTorch 기반 최적화 루프 실행, 체크포인트 저장, 검증 오차 계산.

### 2.3 Experiment Tracker (실험 추적 및 로깅)
- `experiment_id`, `model_name`, `dataset_name`, `hyperparameters`, `metrics`, `runtime_sec`, `hardware_info` 영구 저장.

---

## 3. CLI 실행 명령어 명세

```powershell
# [1] 연구 질문 및 가설 기반 실험 자동 설계
python -m apps.cli.main plan-experiment <proposal_id>

# [2] 실제 비행 결함 데이터셋 기반 원클릭 실험 자동화 실행
python -m apps.cli.main run-experiment-pipeline --dataset holybro_pixhawk_flight_01_degraded_benchmark

# [3] 기록된 실험 이력 및 SOTA 성능 비교표 조회
python -m apps.cli.main list-experiments
```

---

## 4. 사용자 직접 검증 계획 및 테스트 명령어 세트 (Verification Commands)

사용자가 PowerShell 터미널에서 직접 실행하여 각 기능을 검증할 수 있는 명령어 세트입니다.

### 4.1 자동화 단위 테스트 실행
```powershell
pytest tests/test_experiment_agent.py -v
```

### 4.2 실제 실험 파이프라인 가동 및 결과 확인
```powershell
python -m apps.cli.main run-experiment-pipeline --dataset holybro_pixhawk_flight_01_degraded_benchmark
python -m apps.cli.main list-experiments
```
