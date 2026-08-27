"""Flight Telemetry Preprocessing and Degradation Injection Package."""

from packages.telemetry.degradation_injector import PhysicsDegradationInjector
from packages.telemetry.extractor import TelemetryExtractor
from packages.telemetry.models import DegradationConfig, DegradationType, NormalizedDatasetMeta, TelemetryFrame
from packages.telemetry.normalizer import TelemetryNormalizer

__all__ = [
    "TelemetryFrame",
    "DegradationType",
    "DegradationConfig",
    "NormalizedDatasetMeta",
    "TelemetryExtractor",
    "TelemetryNormalizer",
    "PhysicsDegradationInjector",
]
