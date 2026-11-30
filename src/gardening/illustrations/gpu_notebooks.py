"""Render the Kaggle and Colab notebooks from one template so both use the same interface."""

from __future__ import annotations

import json
from pathlib import Path

NOTEBOOKS = {"kaggle": "notebooks/kaggle_generate.ipynb", "colab": "notebooks/colab_generate.ipynb"}
WORK = {"kaggle": "/kaggle/working", "colab": "/content"}
REPO_URL = "https://github.com/smokydastona/gardening.git"

_FINAL = {
    "kaggle": "# Kaggle keeps everything in /kaggle/working as notebook output; download the zip from the Output tab.\n"
    "print('Download', ZIP, 'from the notebook Output tab, then commit its folder to plant_illustrations/gpu_results/.')",
    "colab": "from google.colab import files\nfiles.download(ZIP)",
}


def _cell(kind: str, source: str) -> dict:
    cell = {
        "cell_type": kind,
        "metadata": {},
        "source": source.strip("\n").splitlines(keepends=True),
    }
    if kind == "code":
        cell.update({"execution_count": None, "outputs": []})
    return cell


def render(backend: str) -> dict:
    work = WORK[backend]
    cells = [
        _cell(
            "markdown",
            f"""# Illustration GPU job ({backend})
Free tier only: do not buy compute units, upgrade, or enter payment details. Nothing here approves artwork;
results return as **pending human review** candidates. The weekly GPU quota is shown in the {backend.title()}
interface and cannot be read by code, so check it before starting.
Set the values in the second cell, then run every cell in order.""",
        ),
        _cell(
            "code",
            f"""PLANT_ID = "plant-bleeding-heart"   # stable ID from plant_registry.csv
STYLE = "edwardian-watercolour"     # or victorian-engraving
COUNT = 1
COMMIT = "main"                     # pin a full commit SHA for reproducibility
WORK = "{work}"
REPO_URL = "{REPO_URL}"
MAX_MINUTES = 150""",
        ),
        _cell(
            "code",
            """import subprocess, sys
if subprocess.run(["nvidia-smi"]).returncode != 0:
    raise SystemExit("No GPU attached. Change the accelerator to a free GPU, then restart. Nothing was generated.")""",
        ),
        _cell(
            "code",
            """import os
os.chdir(WORK)
if not os.path.isdir("gardening"):
    subprocess.run(["git", "clone", REPO_URL, "gardening"], check=True)
os.chdir("gardening")
subprocess.run(["git", "fetch", "origin", COMMIT], check=True)
subprocess.run(["git", "checkout", "--detach", "FETCH_HEAD"], check=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-e", ".", "diffusers", "transformers", "accelerate", "safetensors"], check=True)""",
        ),
        _cell(
            "code",
            """# Re-runs the evidence gate and model-licence check on this checkout; stops with the reasons if anything fails.
subprocess.run(["gardening", "illustrations", "gpu", "prepare", "--plant", PLANT_ID, "--style", STYLE, "--count", str(COUNT)], check=True)
import glob, json
REQUEST = sorted(glob.glob("plant_illustrations/gpu_jobs/JOB-*/request.json"), key=os.path.getmtime)[-1]
request = json.load(open(REQUEST))
JOB = request["job_id"]
print(JOB)""",
        ),
        _cell(
            "code",
            """# Download the exact checkpoint named in the manifest; the runner refuses it if the sha256 differs.
CHECKPOINT = os.path.join(WORK, request["model"]["name"])
if not os.path.isfile(CHECKPOINT):
    subprocess.run(["wget", "-q", "-O", CHECKPOINT, request["model"]["source_url"]], check=True)""",
        ),
        _cell(
            "code",
            """OUT = f"plant_illustrations/gpu_results/{JOB}"
code = subprocess.run([sys.executable, "-m", "gardening.illustrations.gpu_runner", "--request", REQUEST, "--out", OUT,
                       "--checkpoint", CHECKPOINT, "--max-minutes", str(MAX_MINUTES)]).returncode
print("runner exit code", code, "(0 done, 3 no GPU, 4 time budget: rerun to resume, 5 refused, 1 failed)")""",
        ),
        _cell(
            "code",
            f"""import shutil
ZIP = shutil.make_archive(os.path.join(WORK, JOB), "zip", "plant_illustrations/gpu_results", JOB)
{_FINAL[backend]}""",
        ),
    ]
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def write_all(root: Path) -> list[Path]:
    written = []
    for backend, rel in NOTEBOOKS.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(render(backend), indent=1) + "\n", encoding="utf-8")
        written.append(path)
    return written
