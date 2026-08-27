"""Flight Telemetry Data Models and Degradation Injection Schemas."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DegradationType(str, Enum):
    IMU_BIAS_DRIFT = "imu_bias_drift"
    IMU_NOISE_SPIKE = "imu_noise_spike"
    PITOT_TUBE_BLOCKAGE = "pitot_tube_blockage"
    GNSS_DROPOUT = "gnss_dropout"
    GNSS_MULTIPATH_NOISE = "gnss_multipath_noise"
    ACTUATOR_DELAY = "actuator_delay"
    COMM_PACKET_LOSS = "comm_packet_loss"


class TelemetryFrame(BaseModel):
    timestamp_ms: float
    # IMU
    accel_x: float = 0.0
    accel_y: float = 0.0
    accel_z: float = 0.0
    gyro_x: float = 0.0
    gyro_y: float = 0.0
    gyro_z: float = 0.0
    # Attitude
    roll_deg: float = 0.0
    pitch_deg: float = 0.0
    yaw_deg: float = 0.0
    # Airspeed & Actuators
    indicated_airspeed_mps: float = 0.0
    true_airspeed_mps: float = 0.0
    throttle_pct: float = 0.0
    elevator_deg: float = 0.0
    aileron_deg: float = 0.0
    rudder_deg: float = 0.0
    # Power
    battery_voltage_v: float = 0.0
    battery_current_a: float = 0.0
    # Navigation / GNSS Measurements
    lat_deg: float = 0.0
    lon_deg: float = 0.0
    alt_msl_m: float = 0.0
    vel_n_mps: float = 0.0
    vel_e_mps: float = 0.0
    vel_d_mps: float = 0.0
    gnss_fix_type: int = 3  # 3 = 3D Fix

    # Independent Reference Ground Truth
    lat_deg_gt: float = 0.0
    lon_deg_gt: float = 0.0
    alt_msl_m_gt: float = 0.0
    vel_n_mps_gt: float = 0.0
    vel_e_mps_gt: float = 0.0
    vel_d_mps_gt: float = 0.0

    # Injected degradation flags
    is_degraded: bool = False
    degradation_labels: List[str] = Field(default_factory=list)


class DegradationConfig(BaseModel):
    degradation_type: DegradationType
    start_time_ms: float
    duration_ms: float
    intensity: float = 1.0


class NormalizedDatasetMeta(BaseModel):
    dataset_name: str
    total_frames: int
    duration_sec: float
    sampling_rate_hz: float
    modalities_present: List[str]
    source_file: str = ""
    has_injected_degradation: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

