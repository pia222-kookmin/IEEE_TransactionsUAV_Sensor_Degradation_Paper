"""Physics-based Sensor Degradation and Fault Injector for Flight Telemetry."""

from __future__ import annotations

import math
import random
from typing import List, Optional

from packages.telemetry.models import DegradationConfig, DegradationType, TelemetryFrame


class PhysicsDegradationInjector:
    """Injects physically calibrated degradation modes into clean flight telemetry."""

    def __init__(self, random_seed: int = 42):
        self.rng = random.Random(random_seed)

    def inject_single_mode(
        self,
        frames: List[TelemetryFrame],
        config: DegradationConfig,
    ) -> List[TelemetryFrame]:
        """Applies a single degradation regime over a specified time window."""
        end_time_ms = config.start_time_ms + config.duration_ms
        modified_frames: List[TelemetryFrame] = []
        stale_lat = None
        stale_lon = None
        stale_alt = None

        for frame in frames:
            f_copy = frame.model_copy()

            if config.start_time_ms <= f_copy.timestamp_ms <= end_time_ms:
                progress = (f_copy.timestamp_ms - config.start_time_ms) / max(config.duration_ms, 1.0)
                f_copy.is_degraded = True
                f_copy.degradation_labels.append(config.degradation_type.value)

                # 1. IMU Bias Drift (Linear + Random Walk)
                if config.degradation_type == DegradationType.IMU_BIAS_DRIFT:
                    drift_offset = config.intensity * progress * 0.85
                    f_copy.accel_x += drift_offset + self.rng.gauss(0, 0.05)
                    f_copy.accel_y += drift_offset * 0.5 + self.rng.gauss(0, 0.05)
                    f_copy.gyro_z += math.radians(1.2 * progress)

                # 2. Pitot Tube Blockage (Icing / Dynamic Pressure Decay)
                elif config.degradation_type == DegradationType.PITOT_TUBE_BLOCKAGE:
                    decay_factor = math.exp(-0.35 * (progress * (config.duration_ms / 1000.0)))
                    f_copy.indicated_airspeed_mps = f_copy.indicated_airspeed_mps * decay_factor + self.rng.gauss(0, 0.1)

                # 3. GNSS Dropout & Frozen Telemetry
                elif config.degradation_type == DegradationType.GNSS_DROPOUT:
                    if stale_lat is None:
                        stale_lat = f_copy.lat_deg
                        stale_lon = f_copy.lon_deg
                        stale_alt = f_copy.alt_msl_m
                    f_copy.gnss_fix_type = 0  # No 3D Fix
                    # Stale frozen position with pseudo-range multipath jitter
                    f_copy.lat_deg = stale_lat + (self.rng.gauss(0, 5.0) / 111000.0)
                    f_copy.lon_deg = stale_lon + (self.rng.gauss(0, 5.0) / 85000.0)
                    f_copy.alt_msl_m = stale_alt + self.rng.gauss(0, 3.0)
                    f_copy.vel_n_mps = 0.0
                    f_copy.vel_e_mps = 0.0
                    f_copy.vel_d_mps = 0.0

                # 4. GNSS Multipath Noise Spikes
                elif config.degradation_type == DegradationType.GNSS_MULTIPATH_NOISE:
                    noise_radius = config.intensity * 20.0  # up to 20m jumps
                    f_copy.lat_deg += (self.rng.uniform(-1, 1) * noise_radius) / 111000.0
                    f_copy.lon_deg += (self.rng.uniform(-1, 1) * noise_radius) / 85000.0
                    f_copy.alt_msl_m += self.rng.gauss(0, noise_radius * 0.5)

                # 5. IMU Noise Spike
                elif config.degradation_type == DegradationType.IMU_NOISE_SPIKE:
                    if self.rng.random() < 0.3:
                        spike = config.intensity * self.rng.choice([-1, 1]) * 10.0
                        f_copy.accel_z += spike

            modified_frames.append(f_copy)

        return modified_frames

    def create_standard_benchmark_suite(
        self,
        clean_frames: List[TelemetryFrame],
    ) -> List[TelemetryFrame]:
        """Injects a standardized 4-stage sequential degradation scenario."""
        if not clean_frames:
            return []

        t_start = clean_frames[0].timestamp_ms
        t_total = clean_frames[-1].timestamp_ms - t_start

        # Schedule:
        # Phase 1 (0–10s, 0%–16%): Nominal Flight Baseline
        # Phase 2 (10–24s, 16%–40%): Pitot Tube Icing Decay
        # Phase 3 (24–40s, 40%–66%): IMU Thermal Bias Drift
        # Phase 4 (40–60s, 66%–100%): Coupled GNSS Dropout & Multipath Outage
        c1 = DegradationConfig(
            degradation_type=DegradationType.PITOT_TUBE_BLOCKAGE,
            start_time_ms=t_start + t_total * 0.166,
            duration_ms=t_total * 0.233,
            intensity=1.0,
        )
        c2 = DegradationConfig(
            degradation_type=DegradationType.IMU_BIAS_DRIFT,
            start_time_ms=t_start + t_total * 0.40,
            duration_ms=t_total * 0.266,
            intensity=1.0,
        )
        c3 = DegradationConfig(
            degradation_type=DegradationType.GNSS_DROPOUT,
            start_time_ms=t_start + t_total * 0.666,
            duration_ms=t_total * 0.334,
            intensity=1.0,
        )

        res = clean_frames
        for cfg in [c1, c2, c3]:
            res = self.inject_single_mode(res, cfg)

        return res
