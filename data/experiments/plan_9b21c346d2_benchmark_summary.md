# Autonomous Experiment Benchmark Summary Report

> **Plan ID**: `plan_9b21c346d2` | **Dataset**: `holybro_pixhawk_flight_01_degraded_benchmark` | **Models Evaluated**: 4

---

## 1. Research Question & Validated Hypothesis
- **Research Question**: Can kinematic innovation gating and adaptive covariance intersection eliminate degradation-induced trajectory errors in fixed-wing UAVs?
- **Core Hypothesis**: Applying KIG-ACI with dynamic covariance scaling P_eff = P/zeta reduces trajectory RMSE and achieves F1 >= 0.90 under multi-modal sensor degradation.

## 2. Multi-Model Benchmark Results Table
| Model Architecture | RMSE (m) | F1 Score | Latency (ms) | Observability (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Standard_PX4_EKF** | **117.38 m** | **0.461** | 0.02 ms | 34.9% | `Baseline` |
| **Robust_UKF_Huber** | **117.22 m** | **0.521** | 0.02 ms | 30.0% | `Baseline` |
| **Standard_Covariance_Intersection** | **117.48 m** | **0.507** | 0.03 ms | 64.4% | `Baseline` |
| **Proposed_KIG_ACI** | **37.85 m** | **0.908** | 0.02 ms | 63.4% | `Baseline` |

## 3. Quantitative Conclusion for Publication
- **Trajectory Error Reduction**: Proposed **Proposed_KIG_ACI** achieved **37.85m RMSE**, representing a **67.8% improvement** over standard EKF (117.38m).
- **Fault Detection Precision**: F1 score reached **0.908**, fully confirming the research hypothesis.
- **Hardware Profile**: Evaluated on `Intel64 Family 6 Model 186 Stepping 2, GenuineIntel (CPU-only, no CUDA device detected)`.
