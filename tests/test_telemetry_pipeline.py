"""Unit Tests for Telemetry Ingestion and Physics Degradation Injection."""

import os
from packages.telemetry.degradation_injector import PhysicsDegradationInjector
from packages.telemetry.extractor import TelemetryExtractor
from packages.telemetry.models import DegradationConfig, DegradationType, TelemetryFrame
from packages.telemetry.normalizer import TelemetryNormalizer


def test_telemetry_extractor_scan():
    """Verifies that TelemetryExtractor safely scans zip files in data/telemetry."""
    ext = TelemetryExtractor()
    archives = ext.scan_archives()
    assert isinstance(archives, list)
    # If zip files exist in data/telemetry, verify structure
    if archives:
        assert "file_name" in archives[0]


def test_telemetry_synthetic_generation_and_normalization(tmp_path):
    """Verifies generation and normalization of flight frames."""
    norm = TelemetryNormalizer(output_dir=str(tmp_path))
    frames = norm.generate_synthetic_fixed_wing_flight(duration_sec=10.0, sampling_rate_hz=50.0)
    assert len(frames) == 500
    assert frames[0].accel_z > 0
    assert frames[0].battery_voltage_v > 20.0

    meta = norm.save_dataset(frames, dataset_name="test_flight")
    assert meta.total_frames == 500
    assert meta.sampling_rate_hz == 50.0
    assert os.path.exists(meta.source_file)


def test_physics_degradation_injection():
    """Verifies physics-based degradation modes injection."""
    norm = TelemetryNormalizer()
    frames = norm.generate_synthetic_fixed_wing_flight(duration_sec=20.0, sampling_rate_hz=50.0)
    injector = PhysicsDegradationInjector()

    cfg = DegradationConfig(
        degradation_type=DegradationType.IMU_BIAS_DRIFT,
        start_time_ms=5000.0,
        duration_ms=5000.0,
        intensity=2.0,
    )
    degraded = injector.inject_single_mode(frames, cfg)
    degraded_frames = [f for f in degraded if f.is_degraded]
    assert len(degraded_frames) > 0
    assert "imu_bias_drift" in degraded_frames[0].degradation_labels
