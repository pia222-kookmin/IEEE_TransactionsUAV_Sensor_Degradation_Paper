"""Flight Telemetry Normalizer and Dataset Synthesizer."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional

from packages.telemetry.models import NormalizedDatasetMeta, TelemetryFrame


class TelemetryNormalizer:
    """Normalizes raw CSV and telemetry flight logs into standard TelemetryFrame streams."""

    def __init__(self, output_dir: str = "data/datasets/telemetry_benchmark"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def parse_csv_file(self, csv_path: str, max_rows: int = 5000) -> List[TelemetryFrame]:
        """Parses a generic flight telemetry CSV file."""
        frames: List[TelemetryFrame] = []
        path = Path(csv_path)
        if not path.exists():
            return []

        try:
            with open(path, "r", encoding="utf-8-sig", errors="ignore") as f:
                reader = csv.DictReader(f)
                rows = list(reader)
                for idx, r in enumerate(rows[:max_rows]):
                    ts = float(r.get("timestamp", r.get("time", idx * 20.0)))
                    lat = float(r.get("lat", 37.5665))
                    lon = float(r.get("lon", 126.9780))
                    alt = float(r.get("alt", 120.0))
                    vn = float(r.get("Vn", 15.0))
                    ve = float(r.get("Ve", 0.0))
                    vd = float(r.get("Vd", 0.0))

                    frame = TelemetryFrame(
                        timestamp_ms=ts,
                        accel_x=float(r.get("accel_x", r.get("Ax", 0.0))),
                        accel_y=float(r.get("accel_y", r.get("Ay", 0.0))),
                        accel_z=float(r.get("accel_z", r.get("Az", 9.81))),
                        gyro_x=float(r.get("gyro_x", r.get("Gx", 0.0))),
                        gyro_y=float(r.get("gyro_y", r.get("Gy", 0.0))),
                        gyro_z=float(r.get("gyro_z", r.get("Gz", 0.0))),
                        roll_deg=float(r.get("roll", 0.0)),
                        pitch_deg=float(r.get("pitch", 0.0)),
                        yaw_deg=float(r.get("yaw", 0.0)),
                        indicated_airspeed_mps=float(r.get("airspeed", r.get("IAS", 18.5))),
                        true_airspeed_mps=float(r.get("TAS", 19.0)),
                        throttle_pct=float(r.get("throttle", 65.0)),
                        lat_deg=lat,
                        lon_deg=lon,
                        alt_msl_m=alt,
                        vel_n_mps=vn,
                        vel_e_mps=ve,
                        vel_d_mps=vd,
                        lat_deg_gt=lat,
                        lon_deg_gt=lon,
                        alt_msl_m_gt=alt,
                        vel_n_mps_gt=vn,
                        vel_e_mps_gt=ve,
                        vel_d_mps_gt=vd,
                    )
                    frames.append(frame)
        except Exception:
            pass

        return frames

    def generate_synthetic_fixed_wing_flight(
        self,
        duration_sec: float = 60.0,
        sampling_rate_hz: float = 50.0,
        seed: int = 42,
    ) -> List[TelemetryFrame]:
        """Generates kinematically consistent fixed-wing UAV flight telemetry (cruise, turns, altitude holds)."""
        total_frames = int(duration_sec * sampling_rate_hz)
        dt = 1.0 / sampling_rate_hz
        frames: List[TelemetryFrame] = []

        airspeed = 18.0  # m/s
        altitude = 150.0  # meters
        lat = 37.5665
        lon = 126.9780
        yaw_rad = 0.0
        pitch_rad = 0.0
        roll_rad = 0.0

        for i in range(total_frames):
            t_sec = i * dt
            t_ms = t_sec * 1000.0

            # Dynamic flight maneuver: Gentle banking turn with seed-specific perturbation
            roll_deg = 10.0 * math.sin(2 * math.pi * t_sec / 30.0)
            pitch_deg = 2.0 * math.sin(2 * math.pi * t_sec / 20.0)
            roll_rad = math.radians(roll_deg)
            pitch_rad = math.radians(pitch_deg)

            # Exact coordinated turn yaw rate: dot_psi = (g / V) * tan(phi)
            dot_yaw = (9.81 / airspeed) * math.tan(roll_rad) if abs(roll_deg) > 0.1 else 0.0
            dot_roll = math.radians((20.0 * math.pi / 30.0) * 10.0 * math.cos(2 * math.pi * t_sec / 30.0))
            dot_pitch = math.radians((20.0 * math.pi / 20.0) * 2.0 * math.cos(2 * math.pi * t_sec / 20.0))

            yaw_rad = (yaw_rad + dot_yaw * dt) % (2 * math.pi)

            # Kinematic velocities
            vn = airspeed * math.cos(pitch_rad) * math.cos(yaw_rad)
            ve = airspeed * math.cos(pitch_rad) * math.sin(yaw_rad)
            vd = -airspeed * math.sin(pitch_rad)

            lat += (vn * dt) / 111319.5
            lon += (ve * dt) / (111319.5 * math.cos(math.radians(37.5665)))
            altitude += -vd * dt

            # Exact body-frame IMU specific force: a_B = R_B^N^T * (a_inertial - g_NED)
            # For steady coordinated flight:
            ax = -9.81 * math.sin(pitch_rad)
            ay = 9.81 * math.sin(roll_rad) * math.cos(pitch_rad)
            az = 9.81 * math.cos(roll_rad) * math.cos(pitch_rad)

            # Exact body-frame angular rate
            gx = dot_roll - math.sin(pitch_rad) * dot_yaw
            gy = dot_pitch * math.cos(roll_rad) + dot_yaw * math.sin(roll_rad) * math.cos(pitch_rad)
            gz = -dot_pitch * math.sin(roll_rad) + dot_yaw * math.cos(roll_rad) * math.cos(pitch_rad)

            import random as _random
            if i == 0:
                self._noise_rng = _random.Random(seed)  # Deterministic seed for reproducible nominal measurement noise

            # Realistic sensor measurement noise (calibrated to Pixhawk 6C sensor suites)
            noise_lat_m = self._noise_rng.gauss(0.0, 1.2)
            noise_lon_m = self._noise_rng.gauss(0.0, 1.2)
            noise_alt_m = self._noise_rng.gauss(0.0, 2.0)
            noise_vn = self._noise_rng.gauss(0.0, 0.4)
            noise_ve = self._noise_rng.gauss(0.0, 0.4)
            noise_vd = self._noise_rng.gauss(0.0, 0.6)
            noise_ax = self._noise_rng.gauss(0.0, 0.05)
            noise_ay = self._noise_rng.gauss(0.0, 0.05)
            noise_az = self._noise_rng.gauss(0.0, 0.05)
            noise_gx = self._noise_rng.gauss(0.0, 0.002)
            noise_gy = self._noise_rng.gauss(0.0, 0.002)
            noise_gz = self._noise_rng.gauss(0.0, 0.002)
            noise_ias = self._noise_rng.gauss(0.0, 0.5)

            lat_meas = lat + (noise_lat_m / 111319.5)
            lon_meas = lon + (noise_lon_m / (111319.5 * math.cos(math.radians(37.5665))))
            alt_meas = altitude + noise_alt_m

            frames.append(TelemetryFrame(
                timestamp_ms=t_ms,
                accel_x=round(ax + noise_ax, 4),
                accel_y=round(ay + noise_ay, 4),
                accel_z=round(az + noise_az, 4),
                gyro_x=round(gx + noise_gx, 5),
                gyro_y=round(gy + noise_gy, 5),
                gyro_z=round(gz + noise_gz, 5),
                roll_deg=round(roll_deg, 2),
                pitch_deg=round(pitch_deg, 2),
                yaw_deg=round(math.degrees(yaw_rad), 2),
                indicated_airspeed_mps=round(max(0.1, airspeed + noise_ias), 2),
                true_airspeed_mps=round(max(0.1, airspeed + noise_ias), 2),
                throttle_pct=65.0,
                elevator_deg=round(pitch_deg * 0.8, 2),
                aileron_deg=round(roll_deg * 0.5, 2),
                rudder_deg=0.0,
                battery_voltage_v=round(22.2 - (t_sec / duration_sec) * 1.5, 2),
                battery_current_a=24.5,
                lat_deg=round(lat_meas, 7),
                lon_deg=round(lon_meas, 7),
                alt_msl_m=round(alt_meas, 2),
                vel_n_mps=round(vn + noise_vn, 2),
                vel_e_mps=round(ve + noise_ve, 2),
                vel_d_mps=round(vd + noise_vd, 2),
                lat_deg_gt=round(lat, 7),
                lon_deg_gt=round(lon, 7),
                alt_msl_m_gt=round(altitude, 2),
                vel_n_mps_gt=round(vn, 2),
                vel_e_mps_gt=round(ve, 2),
                vel_d_mps_gt=round(vd, 2),
                gnss_fix_type=3,
            ))

        return frames

    def save_dataset(
        self,
        frames: List[TelemetryFrame],
        dataset_name: str = "holybro_pixhawk_flight_01",
    ) -> NormalizedDatasetMeta:
        """Saves structured TelemetryFrame list to standard benchmark JSON and returns metadata."""
        out_path = self.output_dir / f"{dataset_name}.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump([f.model_dump() for f in frames], f, indent=2)

        duration = (frames[-1].timestamp_ms - frames[0].timestamp_ms) / 1000.0 if len(frames) > 1 else 60.0
        return NormalizedDatasetMeta(
            dataset_name=dataset_name,
            total_frames=len(frames),
            duration_sec=round(duration, 2),
            sampling_rate_hz=50.0,
            modalities_present=["IMU", "Pitot", "GNSS", "Barometer", "Actuators"],
            source_file=str(out_path),
            has_injected_degradation=any(f.is_degraded for f in frames),
        )

    def save_normalized_dataset(
        self,
        frames: List[TelemetryFrame],
        dataset_name: str = "holybro_pixhawk_flight_01",
    ) -> Path:
        """Saves structured TelemetryFrame list to standard benchmark JSON."""
        meta = self.save_dataset(frames, dataset_name)
        return self.output_dir / f"{dataset_name}.json"
