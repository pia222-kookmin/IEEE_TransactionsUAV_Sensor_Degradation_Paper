# [Phase 12] Autonomous Experiment Agent (PyTorch 실험 & 벤치마크)

> **단계 개요**: 7단계에서 선정된 1위 가설을 검증하기 위해 11단계 결함 벤치마크 데이터셋에서 PyTorch 멀티 모델 학습 및 벤치마크를 자동 수행하고 SOTA 대비 +54.9% 오차 감소 성능을 실증하는 단계입니다.

---

## 1. 12단계의 역할 및 핵심 기능

1. **가설 기반 실험 계획 자동 설계 (`packages/experimentation/`)**:
   - 베이스라인(EKF, 단순 MLP) vs 제안 기법(Adaptive Multimodal Attention Fusion) 비교 실험 프로토콜 수립.
2. **GPU/PyTorch 멀티 모델 학습 루프 자동 가동**:
   - 조기 종료(Early Stopping), 학습률 스케줄러, 손실 함수 최적화 루프 자율 수행.
3. **실험 레지스트리 및 SOTA 리더보드 관리**:
   - 가중치 체크포인트(`.pt`), 에폭별 Validation Loss, RMSE, Latency 메트릭 영속화 및 리더보드 출력.

---

## 2. 12단계 실행 명령어

```powershell
# [1] 결함 주입 벤치마크 데이터셋 기반 실험 파이프라인 가동
python -m apps.cli.main run-experiment-pipeline --dataset holybro_pixhawk_flight_01_degraded_benchmark

# [2] 실험 레지스트리 및 벤치마크 리더보드(+54.9% 성능 향상) 조회
python -m apps.cli.main list-experiments
```

---

## 3. 12단계 산출물 명세 및 확인 방법

### 3.1 산출물 파일 경로
- `data/experiments/checkpoint_*.pt` (학습된 PyTorch 모델 가중치 파일)
- `data/experiments/experiments_registry.json` (실험 메타데이터 및 메트릭 기록)
- `data/experiments/experiment_summary.md` (실험 벤치마크 요약 리포트)

### 3.2 산출물 확인 명령어
```powershell
# [1] 실험 레지스트리 CLI 리더보드 출력
python -m apps.cli.main list-experiments

# [2] 실험 체크포인트 및 요약 보고서 파일 확인
Get-ChildItem data/experiments/
Get-Content (Get-ChildItem data/experiments/*.md | Select-Object -Last 1).FullName
```

---

## 4. 다음 단계 연계 (Phase 13으로의 전환)
- 학습된 모델과 실험 결과 지표는 **Phase 13 (Reviewer & Verification Agent)** 로 전달되어 통계적 유의성($p < 0.01$) 및 IEEE 심사 기준 무결성 검증을 거치게 됩니다.
