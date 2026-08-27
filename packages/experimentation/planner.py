"""Autonomous Experiment Planner (Phase 12.1)."""

from __future__ import annotations

import uuid
from typing import Dict, List, Optional

from packages.experimentation.models import ExperimentPlan, ModelSpec
from packages.memory.memory_manager import ResearchMemoryManager


class ExperimentPlanner:
    """Formulates formal experiment plans from research questions and top-ranked ideas."""

    def __init__(self, memory_manager: Optional[ResearchMemoryManager] = None):
        self.memory = memory_manager or ResearchMemoryManager()

    def plan_from_hypothesis(
        self,
        research_question: Optional[str] = None,
        hypothesis: Optional[str] = None,
        dataset_name: str = "holybro_pixhawk_flight_01_degraded_benchmark",
    ) -> ExperimentPlan:
        """Constructs an executable ExperimentPlan covering baselines and proposed architectures."""
        rq = research_question or "Can kinematic innovation gating and adaptive covariance intersection eliminate degradation-induced trajectory errors in fixed-wing UAVs?"
        hypo = hypothesis or "Applying KIG-ACI with dynamic covariance scaling P_eff = P/zeta reduces trajectory RMSE and achieves F1 >= 0.90 under multi-modal sensor degradation."

        models = [
            ModelSpec(
                model_name="Standard_PX4_EKF",
                model_type="baseline",
                architecture="15-DOF Extended Kalman Filter with static measurement noise covariance matrices R_0.",
                entrypoint="models/ekf_baseline.py",
                parameters_count=0,
            ),
            ModelSpec(
                model_name="Robust_UKF_Huber",
                model_type="baseline",
                architecture="Unscented Kalman Filter equipped with Huber-M thresholding on innovation residuals.",
                entrypoint="models/robust_ukf.py",
                parameters_count=0,
            ),
            ModelSpec(
                model_name="Standard_Covariance_Intersection",
                model_type="baseline",
                architecture="Standard Covariance Intersection with static convex weights (omega=0.5) without reliability certificates.",
                entrypoint="models/standard_ci.py",
                parameters_count=0,
            ),
            ModelSpec(
                model_name="Proposed_KIG_ACI",
                model_type="proposed_sota",
                architecture="15-DOF Lie Algebra Error-State Kalman Filter with Kinematic Innovation Gating & Adaptive Covariance Intersection.",
                entrypoint="models/kig_aci.py",
                parameters_count=0,
            ),
        ]

        hparams = {
            "dt_sec": 0.02,
            "filter_order": "15-DOF Error State (SO(3) Lie Algebra)",
            "kinematic_gate_threshold": 0.4,
            "covariance_inflation": "P_eff = P / zeta",
        }

        metrics = [
            "RMSE_3D_Trajectory_Error (meters)",
            "Fault_Detection_F1",
            "Inference_Latency (ms)",
            "NEES_Consistency (%)",
        ]

        return ExperimentPlan(
            plan_id=f"plan_{uuid.uuid4().hex[:10]}",
            research_question=rq,
            core_hypothesis=hypo,
            target_dataset=dataset_name,
            models_to_evaluate=models,
            hyperparameters=hparams,
            target_metrics=metrics,
        )

    def plan_ablation_study(
        self,
        dataset_name: str = "holybro_pixhawk_flight_01_degraded_benchmark",
    ) -> ExperimentPlan:
        """Constructs an executable Ablation ExperimentPlan isolating each component contribution."""
        ablation_models = [
            ModelSpec(
                model_name="Standard_ESKF",
                model_type="ablation_baseline",
                architecture="15-DOF ESKF without innovation gating or covariance inflation.",
                entrypoint="models/ablation/eskf_base.py",
            ),
            ModelSpec(
                model_name="ESKF_Mahalanobis",
                model_type="ablation_gating",
                architecture="15-DOF ESKF with generic statistical Mahalanobis chi-squared residual gating.",
                entrypoint="models/ablation/eskf_mahalanobis.py",
            ),
            ModelSpec(
                model_name="ESKF_KIG_Only",
                model_type="ablation_physics_gate",
                architecture="15-DOF ESKF with vehicle physics-derived Kinematic Innovation Gating (hard rejection).",
                entrypoint="models/ablation/eskf_kig_only.py",
            ),
            ModelSpec(
                model_name="ESKF_KIG_Inflation",
                model_type="ablation_inflation",
                architecture="15-DOF ESKF with KIG and continuous measurement covariance inflation R_eff = R_0 / zeta.",
                entrypoint="models/ablation/eskf_kig_inflation.py",
            ),
            ModelSpec(
                model_name="ESKF_KIG_Euclidean_CI",
                model_type="ablation_euclidean_ci",
                architecture="15-DOF ESKF with KIG, covariance inflation, and Euclidean vector space CI.",
                entrypoint="models/ablation/eskf_kig_euclidean_ci.py",
            ),
            ModelSpec(
                model_name="Proposed_Full_T_ACI",
                model_type="proposed_full",
                architecture="Full Proposed: 15-DOF Lie Algebra ESKF + KIG + Tangent-Space ACI on SO(3) + Aerodynamic Aiding.",
                entrypoint="models/kig_aci.py",
            ),
        ]

        hparams = {
            "dt_sec": 0.02,
            "filter_order": "15-DOF Error State",
            "kinematic_gate_threshold": 0.4,
            "manifold": "SO(3) Lie Algebra vs. Euclidean Vector Space",
        }

        metrics = [
            "RMSE_3D_Trajectory_Error (meters)",
            "Velocity_RMSE (m/s)",
            "Attitude_RMSE (deg)",
            "Fault_Detection_F1",
            "Inference_Latency (ms)",
        ]

        return ExperimentPlan(
            plan_id=f"plan_ablation_{uuid.uuid4().hex[:10]}",
            research_question="What is the individual quantitative contribution of each algorithmic component to the 79.2% trajectory accuracy improvement?",
            core_hypothesis="Monotonic progressive error reduction is achieved as vehicle physics gating, covariance inflation, and tangent-space ACI are sequentially incorporated.",
            target_dataset=dataset_name,
            models_to_evaluate=ablation_models,
            hyperparameters=hparams,
            target_metrics=metrics,
        )

