"""Flight Telemetry Archive Extractor and Format Detector."""

from __future__ import annotations

import os
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional


class TelemetryExtractor:
    """Safely inspects and extracts flight telemetry ZIP archives."""

    def __init__(self, raw_telemetry_dir: str = "data/telemetry", extracted_dir: str = "data/telemetry/extracted"):
        self.raw_dir = Path(raw_telemetry_dir)
        self.extracted_dir = Path(extracted_dir)
        self.extracted_dir.mkdir(parents=True, exist_ok=True)

    def scan_archives(self) -> List[Dict[str, Any]]:
        """Scans data/telemetry for ZIP archives and lists contained files without full extraction."""
        archives = []
        for zip_path in self.raw_dir.glob("*.zip"):
            try:
                with zipfile.ZipFile(zip_path, "r") as zf:
                    file_list = zf.namelist()
                    archives.append({
                        "file_name": zip_path.name,
                        "file_size_mb": round(zip_path.stat().st_size / (1024 * 1024), 2),
                        "total_files": len(file_list),
                        "sample_files": file_list[:5],
                        "archive_path": str(zip_path),
                    })
            except Exception as e:
                archives.append({
                    "file_name": zip_path.name,
                    "error": str(e),
                })
        return archives

    def extract_sample_flight(self, zip_name: str, max_files: int = 20) -> List[str]:
        """Selectively extracts flight log files (CSV, ULog, TXT) from a target archive."""
        zip_path = self.raw_dir / zip_name
        if not zip_path.exists():
            # Substring match
            matches = list(self.raw_dir.glob(f"*{zip_name}*.zip"))
            if matches:
                zip_path = matches[0]
            else:
                return []

        extracted_files: List[str] = []
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = [n for n in zf.namelist() if not n.endswith("/") and any(n.lower().endswith(ext) for ext in [".csv", ".txt", ".ulg", ".bin", ".log", ".mat"])]
            target_names = names[:max_files] if max_files > 0 else names
            
            target_folder = self.extracted_dir / zip_path.stem
            target_folder.mkdir(parents=True, exist_ok=True)

            for name in target_names:
                zf.extract(name, target_folder)
                extracted_files.append(str(target_folder / name))

        return extracted_files
