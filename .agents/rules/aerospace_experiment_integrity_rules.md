# Aerospace & Navigation Research Engineering Rules

## 1. Data Integrity & Provenance (데이터 무결성 및 출처 진실성)
- **현실적 센서 잡음 필수**: 시뮬레이션 합성 데이터를 생성할 때는 실제 센서 규격(Noise Covariance)에 맞춘 독립적인 가우시안 백색 잡음을 반드시 주입해야 한다. 측정치(measurement)와 정답(ground truth)을 동일하게 복사하여 무잡음(zero-noise) 환경을 만드는 것은 절대 금지한다.
- **출처의 정직한 기술**: 실제 비행 로그를 직접 파싱한 것이 아닌 물리 수식 기반 합성 데이터인 경우, 논문 및 보고서에 "Real Flight Dataset", "RTK-GNSS Sub-centimeter Accuracy" 등으로 허위 기재하지 않고 "Physics-Based 6-DOF Simulation Benchmark"로 명확히 기술해야 한다.

## 2. Root-Cause Logic vs. No Hardcoding (하드코딩 금지 및 근본 원인 분석)
- **임시방편 하드코딩 금지**: 지표 불일치나 성능 저하가 발생했을 때 `pred_faults.append(0)` 같은 임시방편 상수나 if/else 하드코딩으로 우회하지 않는다.
- **물리/동역학 원인 분석**: 항공역학(Aerodynamics), 오차 상태 칼만 필터(ESKF on SO(3)), 피드백 부호, 관측기 구조 등의 이론적 원인을 철저히 분석하여 알고리즘 레벨에서 해결한다.

## 3. Discrete-Time Numerical Filtering (이산 시간 수치 미분 주의)
- **백색 잡음 미분 금지**: 고주파 센서 데이터(50 Hz 이상)에서 백색 잡음이 포함된 신호의 시간 차분(`(r_k - r_{k-1})/dt`)을 직접 취하면 잡음 분산이 $1/\Delta t^2$배로 폭증하여 정상 신호를 결함으로 오판정하게 된다.
- **도약량/필터링 적용**: 혁신 도약율(Innovation Jump Rate) 판정 시 시간 분할에 의한 수치 발산을 피하고, 도약량 자체의 마할라노비스 거리나 저역통과 필터(LPF)를 거쳐 판정한다.

## 4. Objective Metric Trade-Off Discussion (지표 해석의 투명성)
- **일방적 우세 포장 금지**: 제안 기법이 모든 지표에서 일방적으로 우세하다고 과장하지 않는다.
- **트레이드오프 심층 분석**: Standard CI와 같이 특정 지표(NEES 일관성)에서 베이스라인이 우세하게 나타날 경우, "보수적 공분산 팽창으로 인한 추종 오차 증대(Precision-Consistency Trade-off)"와 같은 이론적 배경을 솔직하고 학술적으로 고찰한다.

## 5. Statistical Alignment & Exact Sample Size (통계 표본 크기 및 일치성)
- **표본 수 N의 엄밀한 일치**: t-검정, Wilcoxon 부호순위 검정에 사용된 실제 블록 수($N=30$)와 부트스트랩 리샘플링 수, 논문 본문의 기술 수치를 100% 일치시킨다.
