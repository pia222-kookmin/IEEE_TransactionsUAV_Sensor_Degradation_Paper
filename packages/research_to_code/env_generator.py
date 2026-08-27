"""Environment Generator for Conda, PIP, Dockerfile, and Reproduction Guide (Phase 11.3)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

from packages.research_to_code.models import CodeAnalysisReport, GeneratedEnvSpec


class EnvironmentGenerator:
    """Generates hermetic execution environments (Conda, Docker, PIP, README) from CodeAnalysisReport."""

    def generate_environment(
        self,
        analysis: CodeAnalysisReport,
        target_dir: str = "data/reproduction/generated_env",
    ) -> GeneratedEnvSpec:
        """Generates all configuration files in target directory."""
        out_path = Path(target_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        created: List[str] = []

        # 1. requirements.txt
        req_content = "\n".join(analysis.dependencies) + "\npytest>=7.0.0\n"
        req_file = out_path / "requirements.txt"
        req_file.write_text(req_content, encoding="utf-8")
        created.append(str(req_file))

        # 2. environment.yml (Conda)
        conda_content = f"""name: uav-research-reproduction
channels:
  - pytorch
  - nvidia
  - conda-forge
  - defaults
dependencies:
  - python={analysis.python_version}
  - pytorch
  - torchvision
  - pytorch-cuda={analysis.cuda_version}
  - pip
  - pip:
"""
        for dep in analysis.dependencies:
            if not dep.startswith("torch"):
                conda_content += f"      - {dep}\n"
        conda_content += "      - pytest\n"
        env_file = out_path / "environment.yml"
        env_file.write_text(conda_content, encoding="utf-8")
        created.append(str(env_file))

        # 3. Dockerfile
        docker_content = f"""# Autonomous AI Research Harness Container Environment
FROM nvidia/cuda:{analysis.cuda_version}.0-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \\
    python3-pip \\
    python3-dev \\
    git \\
    ffmpeg \\
    libsm6 \\
    libxext6 \\
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

COPY requirements.txt /workspace/
RUN pip install --no-cache-dir -r requirements.txt

COPY . /workspace/

CMD ["python3", "eval.py", "--dataset", "data/telemetry_benchmark/"]
"""
        docker_file = out_path / "Dockerfile"
        docker_file.write_text(docker_content, encoding="utf-8")
        created.append(str(docker_file))

        # 4. README.md (Reproduction Guide)
        readme_content = f"""# Research Reproduction Package: {analysis.paper_id}

> **Target Repository**: `{analysis.repo_url}`  
> **CUDA Spec**: `{analysis.cuda_version}` | **Python**: `{analysis.python_version}`

---

## 1. Quick Start (Conda)
```powershell
conda env create -f environment.yml
conda activate uav-research-reproduction
python train.py --config configs/flight_train.yaml
python eval.py --weights checkpoints/best_fusion.pt
```

## 2. Docker Reproduction
```powershell
docker build -t uav-fusion-reproduction:latest .
docker run --gpus all -v $(pwd)/data:/workspace/data uav-fusion-reproduction:latest
```

## 3. Detected Models & Entrypoints
- **Primary Model**: `{', '.join(analysis.model_classes)}`
- **Entrypoints**: `{', '.join(analysis.entrypoints)}`
- **Target Metrics**: `{', '.join(analysis.evaluation_metrics)}`
"""
        readme_file = out_path / "README.md"
        readme_file.write_text(readme_content, encoding="utf-8")
        created.append(str(readme_file))

        return GeneratedEnvSpec(
            target_dir=str(out_path),
            created_files=created,
        )
