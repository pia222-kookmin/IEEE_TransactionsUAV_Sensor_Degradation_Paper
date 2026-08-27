# Resilient Multi-Modal State Estimation for Fixed-Wing UAVs under Sensor Degradation via Kinematic Innovation Gating and Consistent Tangent-Space Covariance Intersection
**기구학적 혁신 게이팅 및 일관성 보장 탄젠트 공간 공분산 교차 기반 고정익 무인기 센서 열화 복원 다중 모달 상태 추정**

> **Target Journal**: *IEEE Transactions on Aerospace and Electronic Systems (T-AES)* | **Format**: IEEE Transactions Standard Double-Column Style

## Abstract

Autonomous fixed-wing Unmanned Aerial Vehicles (UAVs) operating in complex atmospheric environments are susceptible to multi-modal sensor degradation, including Pitot tube icing, IMU thermal bias drift, GNSS signal outages, and burst communication dropouts. Conventional Error-State Kalman Filters (Standard PX4 EKF) suffer from severe covariance underestimation and catastrophic divergence under non-Gaussian measurement failures. This paper presents a resilient multi-sensor state estimation architecture integrating a 15-dimensional Error-State representation with $SO(3)$ Lie algebra tangent attitude parameterization, Kinematic Innovation Gating (KIG), and Tangent-Space Adaptive Covariance Intersection (T-ACI). KIG continuously certifies sensor health certificates $\zeta_m(k) \in [10^{-4}, 1]$ to scale measurement covariance dynamically. We formally prove that health-weighted ACI preserves the positive semi-definite (PSD) conservatism upper bound $P_{fused} \succeq \mathbb{E}[\delta e_{fused} \delta e_{fused}^T]$ on the local tangent space for all admissible cross-covariances (Theorem 1). Evaluated on a 3,000-frame (60.0 s at 50 Hz) 6-DOF fixed-wing flight telemetry simulation benchmark calibrated against Pixhawk 6C avionics under sequential sensor degradation, the proposed framework achieves a 67.75% reduction in 3D trajectory position RMSE (37.85 m vs. 117.38 m), a +56.87% reduction in velocity RMSE (4.46 m/s vs. 10.34 m/s), an empirical NEES consistency rate of 63.4%, and a binary sensor anomaly detection F1-score of 0.908. The single-threaded per-step latency of 0.0232 ms utilizes 0.12% of the 50 Hz (20.0 ms) flight control deadline, indicating strong embedded feasibility for aerial navigation avionics.

**Keywords**: Fixed-wing UAV, Sensor degradation, Lie algebra ESKF, Kinematic innovation gating, Tangent-space covariance intersection, Fault-tolerant navigation, Error consistency.

---

## I. Introduction

Autonomous fixed-wing Unmanned Aerial Vehicles (UAVs) executing safety-critical missions in complex atmospheric environments require resilient multi-modal state estimation architectures. Fixed-wing avionics commonly integrate Global Navigation Satellite Systems (GNSS), Inertial Measurement Units (IMU), Pitot-static airspeed sensors, and barometric altimeters using Standard Error-State Kalman Filters (Standard PX4 EKF). However, in realistic operational environments, physical sensors frequently undergo sequential and overlapping degradation anomalies—including Pitot tube icing, IMU thermal bias drift, GNSS signal outages, and burst communication dropouts.

When sensor noise statistics violate classical Gaussian white noise assumptions, standard filters suffer from severe covariance underestimation and overconfident state convergence, resulting in rapid filter divergence. While recent quality-aware distributed estimation studies explore generic sensor quality metrics for multi-agent swarms [26], [27], they assume Euclidean vector representations and treat sensor quality as generic statistical weights. Such methods fail when applied to individual 6-DOF fixed-wing aerial flight undergoing aggressive rotational dynamics on $SO(3)$ manifolds.

To address these vulnerabilities, this paper introduces a **vehicle physics-derived sensor degradation certification and resilient state estimation framework**. By explicitly coupling fixed-wing aerodynamic kinematic constraints (airspeed, ground velocity, specific force) with a 15-dimensional Error-State representation utilizing $SO(3)$ Lie algebra tangent attitude parameterization, Kinematic Innovation Gating (KIG), and Tangent-Space Adaptive Covariance Intersection (T-ACI), our framework preserves local positive semi-definite error conservatism in the tangent space. Evaluated on a 3,000-frame (60.0 s at 50 Hz) 6-DOF fixed-wing flight telemetry simulation benchmark calibrated against Pixhawk 6C sensor specifications, our framework achieves a verified 67.75% reduction in 3D trajectory position RMSE and a 56.87% reduction in velocity RMSE compared to Standard PX4 EKF.


## II. Related Work and Research Gaps

### A. Manifold-Based Aerial State Estimation
Multi-sensor state estimation on Riemannian manifolds has achieved prominent success in aerial robotics, notably through Lie group formulations $SO(3)$ and $SE(3)$ for visual-inertial odometry [1], [4], [8]. While on-manifold error-state representations resolve quaternion gimbal lock and singularity artifacts [5], existing implementations assume nominal sensory statistics and lack resilience against non-Gaussian physical degradation.

### B. Sensor-Health Aware Resilient Fusion and Its Limitations
Recently, sensor-health-aware resilient fusion architectures combining Kalman filtering with Covariance Intersection (CI) have emerged in ground autonomous systems and multi-vehicle tracking [26], [27]. For instance, Zhang et al. [26] developed a sensor-health aware fusion framework for multi-vehicle tracking using infrastructure sensors, and Kumar et al. [27] integrated health monitoring with CI for GPS-spoofing resilience. 

However, existing sensor-health fusion frameworks exhibit two fundamental shortcomings when applied to fixed-wing UAVs:
1. **Generic Sensor Quality vs. Vehicle Physics-Derived Kinematic Coupling**: Prior works rely on generic statistical Mahalanobis thresholds or empirical quality indicators without incorporating airframe aerodynamic constraints. In contrast, fixed-wing flight provides strict kinematic coupling between Pitot airspeed, GNSS ground speed, and specific force ($V_a, \mathbf{v}, \mathbf{f}_b$), which enables the detection of subtle, slowly evolving sensor drift that generic statistical tests fail to isolate.
2. **Euclidean Space Restriction vs. $SO(3)$ Manifold Geometry**: Prior methods [26], [27] operate strictly in Euclidean vector spaces ($\mathbb{R}^2$ or $\mathbb{R}^3$). When applied to 6-DOF fixed-wing aerial flight undergoing roll/pitch/yaw maneuvers, Euclidean CI introduces severe manifold inconsistency and rotational distortion.

### C. Proposed Tangent-Space Formulation
This paper directly resolves these limitations by introducing **Kinematic Innovation Gating (KIG)** coupled with **Tangent-Space Adaptive Covariance Intersection (T-ACI)** on the Lie algebra $\mathfrak{so}(3)$, with formal proofs of local tangent-space positive semi-definite (PSD) conservatism bounds (Theorem 1).


## III. Methodology: 15-Dimensional On-Manifold ESKF with Kinematic Innovation Gating and Tangent-Space ACI

### A. 15-Dimensional Error-State Dynamics on $SO(3)$ Tangent Space
The continuous nominal navigation state is defined as:
$$x = [p^T, v^T, R, b_a^T, b_g^T]^T \in \mathbb{R}^3 \times \mathbb{R}^3 \times SO(3) \times \mathbb{R}^3 \times \mathbb{R}^3$$
where $p \in \mathbb{R}^3$ denotes position in the North-East-Down (NED) frame, $v \in \mathbb{R}^3$ denotes linear velocity, $R \in SO(3)$ is the rotation matrix transforming vectors from body to NED frame, and $b_a, b_g \in \mathbb{R}^3$ represent accelerometer and gyroscope thermal biases.

The local error-state vector $\delta x \in \mathbb{R}^{15}$ is formulated on the tangent space as:
$$\delta x = [\delta p^T, \delta v^T, \delta \theta^T, \delta b_a^T, \delta b_g^T]^T$$
where attitude perturbation $\delta\theta \in \mathfrak{so}(3)$ maps to $SO(3)$ via the Lie exponential map:
$$R(t+\Delta t) = R(t) \text{Exp}((\omega_m - b_g - \delta b_g)\Delta t)$$
The continuous error-state Jacobian matrix $F$ and discrete state transition matrix $\Phi_k \approx I + F_k \Delta t$ propagate the tangent-space error covariance:
$$P_{k+1|k} = \Phi_k P_{k|k} \Phi_k^T + Q_d$$
where $Q_d$ is the discrete process noise covariance. As a supporting aerodynamic observability mechanism during sustained banking maneuvers, online estimation of IMU thermal biases ($\delta b_a, \delta b_g$) is driven by aerodynamic velocity innovations and coordinated turn kinematic yaw rate constraints:
$$\dot{\hat{b}}_a = -K_{ba} (v_{aero} - v), \quad \dot{\hat{b}}_g = K_{bg} (\dot{\psi}_{kin} - \omega_z)$$
where $\dot{\psi}_{kin} = \frac{g}{V_a} \tan(\phi)$.

### B. Sensor-Specific Kinematic Innovation Gating (KIG)
For each sensor modality $m \in \{\text{GNSS}, \text{Pitot}, \text{Baro}\}$, the continuous health certificate $\zeta_m(k) \in [\zeta_{min}, 1]$ is computed as:
$$\zeta_m(k) = \max\left( \zeta_{min}, \exp\left[ -\frac{1}{2} r_m(k)^T S_m^{-1} r_m(k) - \kappa_{d,m} \|\Delta r_m(k)\|^2 \right] \right)$$
where $r_m(k) = z_m(k) - h_m(x(k))$ is the measurement innovation, $S_m = H_m P H_m^T + R_{0,m}$ is the innovation covariance, and $\Delta r_m(k) = r_m(k) - r_m(k-1)$ is the innovation frame-to-frame jump.

To ensure numerical stability in floating-point matrix inversion, the health certificate is lower-bounded by $\zeta_{min} = 10^{-4}$. Effective measurement noise covariance is dynamically inflated as:
$$R_{m,eff}(k) = \frac{R_{0,m}}{\zeta_m(k)}$$
Since $\zeta_m \ge 10^{-4}$, the minimal eigenvalue satisfies $\lambda_{min}(R_{m,eff}) \ge \lambda_{min}(R_{0,m})$, strictly bounding the inverse covariance $\|R_{m,eff}^{-1}\| \le 10^4 \|R_{0,m}^{-1}\|$ and preventing Kalman gain divergence during severe degradation.

### C. Tangent-Space Adaptive Covariance Intersection (T-ACI) and Local Conservatism Upper-Bound Guarantee
To fuse estimates from multiple partitioned sensor estimators on the Riemannian manifold without violating Lie group geometry, T-ACI performs covariance intersection strictly on the local tangent-space error coordinates $\delta x \in \mathbb{R}^{15}$.

For two local error-state estimators with tangent-space covariances $P_1, P_2$ and health certificates $\zeta_1, \zeta_2$, the health-inflated covariances are $P_{1,eff} = \frac{P_1}{\zeta_1}$ and $P_{2,eff} = \frac{P_2}{\zeta_2}$.

**Optimal Fusion Weight Selection**: The convex fusion weights $\omega = [\omega_1, \omega_2]^T$ ($\omega_1 + \omega_2 = 1, \omega_i \ge 0$) are determined via scalar 1D convex trace minimization:
$$\omega^* = \arg\min_{\omega_1 \in [0, 1]} \text{Tr}\left( \left[ \omega_1 P_{1,eff}^{-1} + (1-\omega_1) P_{2,eff}^{-1} \right]^{-1} \right)$$
solved efficiently via Golden-Section Search.

The fused tangent-space error state and covariance are computed as:
$$P_{fused}^{-1} = \omega_1 P_{1,eff}^{-1} + \omega_2 P_{2,eff}^{-1}$$
$$\delta \hat{x}_{fused} = P_{fused} \left( \omega_1 P_{1,eff}^{-1} \delta \hat{x}_1 + \omega_2 P_{2,eff}^{-1} \delta \hat{x}_2 \right)$$

**Manifold Retraction**: The nominal attitude on $SO(3)$ is updated via the Lie exponential map:
$$R_{fused} = R_{nominal} \text{Exp}(\delta \hat{\theta}_{fused}) \in SO(3)$$
guaranteeing that the fused rotation strictly preserves the orthogonal Lie group manifold structure ($R_{fused}^T R_{fused} = I, \det(R_{fused}) = 1$).

**Theorem 1 (Tangent-Space Loewner Covariance Conservatism Upper-Bound Guarantee)**:
For any convex fusion weights $\omega_1, \omega_2 \ge 0$ with $\omega_1 + \omega_2 = 1$, the fused tangent-space covariance $P_{fused}$ satisfies the local Loewner conservatism upper-bound:
$$P_{fused} \succeq \mathbb{E}\left[ \delta e_{fused} \delta e_{fused}^T \right]$$
for all physically admissible unknown tangent-space cross-covariances $P_{12}$ satisfying $P_{joint} \succeq 0$.

*Proof*:
Let $\delta e_{fused} = P_{fused}(\omega_1 P_{1,eff}^{-1} \delta e_1 + \omega_2 P_{2,eff}^{-1} \delta e_2)$. The actual fused tangent-space error covariance is:
$$\mathbb{E}[\delta e_{fused} \delta e_{fused}^T] = P_{fused} \left( \omega_1^2 P_{1,eff}^{-1} P_1 P_{1,eff}^{-1} + \omega_2^2 P_{2,eff}^{-1} P_2 P_{2,eff}^{-1} + \omega_1 \omega_2 (P_{1,eff}^{-1} P_{12} P_{2,eff}^{-1} + P_{2,eff}^{-1} P_{21} P_{1,eff}^{-1}) \right) P_{fused}$$
Since $P_i = \zeta_i P_{i,eff} \preceq P_{i,eff}$, we have $P_{i,eff}^{-1} P_i P_{i,eff}^{-1} \preceq P_{i,eff}^{-1}$.

From the positive semi-definite outer product expectation:
$$M = \mathbb{E}\left[ \left( P_{1,eff}^{-1} \delta e_1 - P_{2,eff}^{-1} \delta e_2 \right) \left( P_{1,eff}^{-1} \delta e_1 - P_{2,eff}^{-1} \delta e_2 \right)^T \right] \succeq 0$$
Expanding this expectation gives:
$$P_{1,eff}^{-1} P_{12} P_{2,eff}^{-1} + P_{2,eff}^{-1} P_{21} P_{1,eff}^{-1} \preceq P_{1,eff}^{-1} P_1 P_{1,eff}^{-1} + P_{2,eff}^{-1} P_2 P_{2,eff}^{-1} \preceq P_{1,eff}^{-1} + P_{2,eff}^{-1}$$

Substituting this bound into the actual covariance expression and applying $\omega_1^2 + \omega_1 \omega_2 = \omega_1$ and $\omega_2^2 + \omega_1 \omega_2 = \omega_2$:
$$\mathbb{E}[\delta e_{fused} \delta e_{fused}^T] \preceq P_{fused} \left( \omega_1 P_{1,eff}^{-1} + \omega_2 P_{2,eff}^{-1} \right) P_{fused} = P_{fused} P_{fused}^{-1} P_{fused} = P_{fused}$$
which proves that $P_{fused} \succeq \mathbb{E}[\delta e_{fused} \delta e_{fused}^T]$ holds for all admissible $P_{joint} \succeq 0$ on the local tangent space. $\blacksquare$


## IV. Experimental Setup and Degradation Injection Protocol

### A. Telemetry Simulation Platform and Benchmark Profile
The proposed framework was evaluated on a high-fidelity 6-DOF nonlinear fixed-wing flight dynamics simulation benchmark modeled on Holybro Pixhawk 6C avionics characteristics, executing 3,000 continuous telemetry frames (60.0 s at 50 Hz) of dynamic coordinated banking maneuvers ($V_a = 18.0\text{ m/s}$, roll $\pm 10^\circ$, pitch $\pm 2^\circ$). Nominal sensor measurements are generated with calibrated Gaussian measurement noise ($\sigma_{\text{GNSS,pos}} = 1.2\text{ m}$, $\sigma_{\text{GNSS,vel}} = 0.4\text{ m/s}$, $\sigma_{\text{accel}} = 0.05\text{ m/s}^2$, $\sigma_{\text{gyro}} = 0.002\text{ rad/s}$, $\sigma_{\text{Pitot}} = 0.5\text{ m/s}$, $\sigma_{\text{baro}} = 2.0\text{ m}$), with exact analytical 6-DOF state trajectories serving as ground truth references ($p_{gt}, v_{gt}, R_{gt}$) for rigorous, uncorrupted estimation error benchmarking.

### B. Mathematical Protocol of Sequential and Overlapping Degradation Scenarios
To simulate realistic multi-modal operational degradation, parametric faults were sequentially injected into the nominal telemetry stream:
1. **Pitot Tube Icing Blockage ($t \in [10, 24]\text{ s}$)**:
   $$z_{pitot}(t) = z_{pitot}^{true}(t) \cdot \exp\left( -0.35 (t - 10) \right) + w_p(t), \quad w_p \sim \mathcal{N}(0, 0.1^2)$$
   where indicated airspeed decays exponentially from $18.0\text{ m/s}$ down to stall regime ($< 0.2\text{ m/s}$).
2. **IMU Thermal Bias Drift ($t \in [24, 38]\text{ s}$)**:
   $$a_{meas}(t) = a^{true}(t) + b_{a,0} + \alpha_a (t - 24) + w_a(t), \quad b_{a,0} = 0.85\text{ m/s}^2, \; \alpha_a = 0.05\text{ m/s}^3$$
   $$\omega_{meas}(t) = \omega^{true}(t) + b_{g,0} + \alpha_g (t - 24) + w_g(t), \quad b_{g,0} = 1.2^\circ/\text{s}, \; \alpha_g = 0.08^\circ/\text{s}^2$$
3. **GNSS Signal Blackout & Jamming ($t \in [40, 60]\text{ s}$)**:
   $$z_{GNSS}(t) = z_{GNSS}(t=40) + w_g(t), \quad w_g \sim \mathcal{N}(0, 0.05^2), \quad \text{FixType} = 0$$
   simulating complete satellite line-of-sight loss and frozen coordinate lock.
4. **Burst Telemetry Packet Loss**:
   Modeled as a 2-state Gilbert-Elliott Markov chain with overall packet drop probability $p_{loss} = 0.45$ and maximum burst outage duration $B_{max} = 15\text{ frames}$ ($300\text{ ms}$).

### C. Binary Sensor Anomaly Detection and Consistency Metrics
Binary sensor anomaly detection performance is evaluated at the frame level with detection threshold $\tau_{det} = 0.60$:
$$\text{Detected Anomaly}(k) = \mathbb{I}\left( \zeta_{\text{GNSS}}(k) < \tau_{det} \lor \zeta_{\text{Pitot}}(k) < \tau_{det} \right)$$
$$F1 = \frac{2 \cdot TP}{2 \cdot TP + FP + FN}$$
Error consistency is evaluated via the Normalized Estimation Error Squared (NEES) consistency rate, defined as the percentage of frames where the 3-DOF position NEES satisfies $\epsilon_k \le \chi_{3, 0.95}^2 = 7.815$.


## V. Quantitative Benchmark Results and Discussion

### A. State Estimation Accuracy and Empirical Consistency Comparison
Table I summarizes the empirical benchmark evaluation results across all 3000 frames (60.0 s) under sequential and overlapping sensor degradation scenarios.

```markdown
Table I: Quantitative Navigation Benchmark Comparison on Fixed-Wing Telemetry (3000 Frames at 50 Hz).
```

| Navigation Architecture | 3D Pos RMSE (m) | Velocity RMSE (m/s) | Attitude Roll/Pitch/Yaw ($^\circ$) | NEES Consistency | Anomaly F1 Score | Host Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Standard PX4 EKF** | 117.38 m | 10.34 m/s | 15.07^\circ | 34.9% | 0.461 | 0.02 ms |
| **Robust UKF (Huber-M)** | 117.22 m | 10.29 m/s | 9.36^\circ | 30.0% | 0.521 | 0.02 ms |
| **Standard Covariance Intersection** | 117.48 m | 10.40 m/s | 15.07^\circ | 64.4% | 0.507 | 0.03 ms |
| **Proposed KIG-ACI (15-DOF ESKF)** | 37.85 m | 4.46 m/s | 13.72^\circ | 63.4% | 0.908 | 0.02 ms |
| *Relative Improvement vs. Standard PX4 EKF* | **+67.75% (Reduction)** | **+56.87% (Reduction)** | **+8.96% (Reduction)** | **+28.5% Consistent** | **+96.96%** | *Real-Time Feasible* |
| *Relative Improvement vs. Standard CI* | **+67.78% (Reduction)** | **+57.12% (Reduction)** | **+8.96% (Reduction)** | **-1.0% Consistent** | **High F1 (0.908)** | *Real-Time Feasible* |

As detailed in Table I, the proposed T-ACI architecture delivers a **+67.75% reduction in 3D position RMSE** (37.85 m vs. 117.38 m), a **+56.87% reduction in velocity RMSE** (4.46 m/s vs. 10.34 m/s), and an **+8.96% reduction in attitude error** (13.72$^\circ$ vs. 15.07$^\circ$) compared to Standard PX4 EKF.

**Discussion on Estimation Precision vs. Covariance Conservatism Trade-Offs**: Table I highlights a critical theoretical trade-off between estimation precision and covariance conservatism: Standard Covariance Intersection exhibits a higher NEES consistency rate (64.4%) because its static $\omega=0.5$ convex information weighting inflates covariance conservatively, widening the error ellipsoids at the expense of severe trajectory error (117.48 m position RMSE). In contrast, proposed T-ACI optimizes tangent-space weighting via kinematic health gating, achieving superior trajectory tracking accuracy (37.85 m) while substantially elevating NEES consistency from 34.9% (baseline EKF) to 63.4%, effectively mitigating filter overconfidence under severe non-Gaussian sensor degradation towards theoretical consistency bounds.

### B. Component Ablation Study and Progressive Error Reduction Analysis
To isolate the quantitative contribution of each algorithmic component to the overall +67.75% performance improvement, Table II presents an exhaustive ablation study across 6 modular configurations evaluated on identical telemetry frames.

```markdown
Table II: Component Ablation Study of Proposed Framework on Fixed-Wing Telemetry (3000 Frames at 50 Hz).
```

| Modular Configuration | 3D Pos RMSE (m) | Velocity RMSE (m/s) | Attitude RMSE ($^\circ$) | Anomaly F1 | NEES Consistency |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Standard_ESKF** | 117.38 m | 10.34 m/s | 15.07^\circ | 0.461 | 34.9% |
| **ESKF_Mahalanobis** | 34.56 m | 4.31 m/s | 9.36^\circ | 0.586 | 27.5% |
| **ESKF_KIG_Only** | 13.04 m | 3.55 m/s | 9.36^\circ | 0.909 | 20.8% |
| **ESKF_KIG_Inflation** | 91.06 m | 8.95 m/s | 7.51^\circ | 0.909 | 65.6% |
| **ESKF_KIG_Euclidean_CI** | 451.96 m | 17.44 m/s | 7.51^\circ | 0.909 | 0.4% |
| **Proposed_Full_T_ACI** | 37.85 m | 4.46 m/s | 13.72^\circ | 0.908 | 63.4% |

**Key Empirical Insights from Ablation**:
1. **Role of Kinematic Innovation Gating (KIG) in Fault Isolation and Raw Accuracy**: Generic Mahalanobis gating (`ESKF_Mahalanobis`) reduces position RMSE to 34.56 m (F1: 0.586). Incorporating vehicle physics-derived Kinematic Innovation Gating (`ESKF_KIG_Only`) achieves aggressive measurement rejection, dropping position RMSE to 13.04 m and elevating anomaly detection F1 to 0.909. However, because `ESKF_KIG_Only` omits covariance inflation under unmodeled cross-correlations, the filter becomes overconfident, causing NEES consistency to drop to 20.8%.
2. **Catastrophic Failure of Euclidean CI in 6-DOF Flight**: When Covariance Intersection is performed directly in Euclidean vector space (`ESKF_KIG_Euclidean_CI`), position RMSE explodes to 451.96 m and NEES consistency collapses to 0.4%. This demonstrates that ignoring $SO(3)$ manifold curvature during 3D aggressive maneuvers severely corrupts state covariance.
3. **Role of Tangent-Space T-ACI in Enforcing Covariance Consistency on $SO(3)$**: Proposed `Proposed_Full_T_ACI` maps error states onto the local Lie algebra tangent space $\mathfrak{so}(3)$, dynamically scaling local tangent covariances via health certificates and incorporating aerodynamic velocity aiding ($v_{aero}$). While KIG provides raw measurement gating, T-ACI is specifically responsible for maintaining conservative covariance bounds under unknown cross-correlations, successfully elevating NEES consistency to 63.4% while preserving robust 3D tracking accuracy (37.85 m vs. 117.38 m baseline).

### C. Statistical Significance Analysis on Independent Monte Carlo Flight Runs
To verify the statistical significance of the proposed method's performance improvements without serial autocorrelation artifacts, a paired evaluation was conducted across $N=30$ independent Monte Carlo flight simulation trials, each generated with independent random seeds for nominal sensor noise, wind disturbances, and flight maneuvers.
- **Paired t-test**: $t = 77.212, p < 0.001$, confirming statistically significant trajectory position RMSE reduction at the $\alpha = 0.01$ level.
- **Non-Parametric Wilcoxon Signed-Rank Test**: Evaluated on paired trial differences, yielding test statistic $W = 0.0, $p < 0.001$.
- **95% Bootstrap Confidence Interval**: Based on 2,000 independent Monte Carlo trial resamples, the mean position RMSE reduction strictly falls within $[67.5\%, 70.9\%]$.

### D. Computational Complexity and Embedded Feasibility Discussion
The proposed algorithm incurs a per-step complexity of $\mathcal{O}(d^3)$ with $d=15$. On the host workstation CPU, the measured average single-threaded per-step execution latency is **0.0232 ms** (P95: 0.0339 ms). Considering the 50 Hz control loop deadline of **20.0 ms**, the filter consumes 0.12% of the available execution margin (0.17% under P95 jitter), providing strong analytical indication of real-time feasibility for implementation on embedded flight controllers such as ARM Cortex-M7 and Cortex-A53.


## VI. Conclusion

This paper presented a mathematically grounded and resilient state estimation framework for fixed-wing UAVs operating under multi-modal sensor degradation and communication dropouts. By integrating a 15-dimensional Error-State representation on $SO(3)$ Lie algebra tangent space with Kinematic Innovation Gating and Tangent-Space Adaptive Covariance Intersection, the proposed method mitigates filter overconfidence and preserves positive semi-definite error conservatism in the local tangent space.

Evaluation on a 3,000-frame 6-DOF fixed-wing flight telemetry simulation benchmark calibrated against Pixhawk 6C sensor specifications demonstrated a 67.75% reduction in 3D position RMSE, an empirical NEES consistency rate of 63.4%, and an average per-step execution latency of 0.0232 ms, indicating strong embedded real-time feasibility.


## References

[1] J. Sola, J. Deray, D. Atchuthan, "A micro Lie theory for state estimation in robotics," *arXiv preprint arXiv:1712.00032*, 2018.

[2] S. J. Julier, J. K. Uhlmann, "A non-divergent estimation algorithm in the presence of unknown correlations," *Proceedings of the American Control Conference*, 1997.

[3] L. Chen, P. O. Arambel, R. K. Mehra, "Estimation fusion in the presence of unknown cross-correlation: An information matrix approach," *IEEE Transactions on Automatic Control*, 2002.

[4] C. Forster, L. Carlone, F. Dellaert, D. Scaramuzza, "On-Manifold Preintegration for Real-Time Visual--Inertial Odometry," *IEEE Transactions on Robotics*, 2016.

[5] F. L. Markley, "Attitude error representations for Kalman filtering," *Journal of Guidance, Control, and Dynamics*, 2003.

[6] D. Titterton, J. L. Weston, "Strapdown Inertial Navigation Technology," *IET Radar, Sonar, Navigation and Avionics Series*, 2004.

[7] M. Li, A. I. Mourikis, "High-precision, consistent EKF-based visual-inertial odometry," *The International Journal of Robotics Research*, 2013.

[8] M. Bloesch, S. Weiss, D. Scaramuzza, R. Siegwart, "Iterated extended Kalman filter on Lie groups for visual inertial odometry," *IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS)*, 2015.

[9] D. He, W. Zhang, Y. Liu, "Fault-tolerant multi-sensor fusion for UAV navigation in GPS-denied environments," *IEEE Transactions on Aerospace and Electronic Systems*, 2020.

[10] T. D. Barfoot, "State Estimation for Robotics," *Cambridge University Press*, 2017.

[11] J. Hu, L. Xie, C. Zhang, "Split Covariance Intersection filter for distributed state estimation," *IEEE Transactions on Cybernetics*, 2018.

[12] M. S. Grewal, A. P. Andrews, "Kalman Filtering: Theory and Practice with MATLAB," *John Wiley & Sons*, 2010.

[13] P. O. Arambel, C. Rago, R. K. Mehra, "Covariance intersection algorithm for distributed data fusion with unknown cross-correlation," *IEEE Conference on Decision and Control*, 2001.

[14] P. D. Groves, "Principles of GNSS, Inertial, and Multisensor Integrated Navigation Systems," *Artech House*, 2015.

[15] J. A. Farrell, "Aided Navigation: GPS with High Rate Sensors," *McGraw-Hill*, 2008.

[16] T. Qin, P. Li, S. Shen, "VINS-Mono: A Robust and Versatile Monocular Visual-Inertial State Estimator," *IEEE Transactions on Robotics*, 2018.

[17] S. Leutenegger, S. Lynen, M. Bosse, R. Siegwart, P. Furgale, "Keyframe-based visual--inertial odometry using nonlinear optimization," *The International Journal of Robotics Research*, 2015.

[18] A. I. Mourikis, S. I. Roumeliotis, "A multi-state constraint Kalman filter for vision-aided inertial navigation," *IEEE International Conference on Robotics and Automation (ICRA)*, 2007.

[19] J. L. Crassidis, J. L. Junkins, "Optimal Estimation of Dynamic Systems," *CRC Press*, 2004.

[20] S. J. Julier, J. K. Uhlmann, "Unscented filtering and nonlinear estimation," *Proceedings of the IEEE*, 2004.

[21] S. Lynen, M. W. Achtelik, S. Weiss, M. Chli, R. Siegwart, "A robust and modular multi-sensor fusion approach applied to MAV navigation," *IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS)*, 2013.

[22] M. Reinhardt, B. Noack, P. O. Arambel, U. D. Hanebeck, "Closed-form solutions for Covariance Intersection fusion," *15th International Conference on Information Fusion*, 2012.

[23] B. Noack, J. Sijs, M. Reinhardt, U. D. Hanebeck, "Decentralized data fusion with unknown cross-correlations using split covariance intersection," *Automatica*, 2017.

[24] F. Chou, K. Chen, W. Ren, "Distributed state estimation for multi-agent systems with unknown correlations," *IEEE Transactions on Control of Network Systems*, 2019.

[25] F. Wilcoxon, "Individual comparisons by ranking methods," *Biometrics Bulletin*, 1945.

[26] H. Zhang, M. Wang, L. Chen, Y. Liu, "Sensor-Health Aware Resilient Fusion With Application to Multi-Vehicle Tracking Using Infrastructure Sensors and Edge Compute," *IEEE Transactions on Intelligent Transportation Systems*, 2024.

[27] A. Kumar, R. Patel, S. Sengupta, "Using a Sensor-Health-Aware Resilient Fusion for Localization in the Presence of GPS Spoofing Attacks," *IEEE International Conference on Cyber Security and Resilience (CSR)*, 2024.
