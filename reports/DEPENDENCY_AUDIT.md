# Dependency Audit

Date: 2026-11-29. Python >=3.12. Direct dependencies are pinned in `pyproject.toml`, `requirements.txt`
and the resolved set in `requirements.lock.txt` (build backend setuptools 80.9.0).

Direct: pypdf 6.14.2, rapidocr-onnxruntime 1.4.4, opencv-python 5.1.0.95, numpy 2.5.5, Pillow 13.0.0,
reportlab 5.0.0, mistune 3.1.3, pypdfium2 5.15.2, pytest 9.0.3.

## Findings

* **Vulnerability scan: NOT RUN.** The sandbox only reaches `api.github.com`, so `pip-audit` could not query a
  vulnerability database. No claim of "no known vulnerabilities" is made. Technical debt TD-15.
* All GitHub Actions are pinned to 40-hex commit SHAs, every workflow declares `permissions`, and workflow inputs
  pass through `env:` (enforced by `tests/`).
* Notebooks and GPU workflows install nothing at runtime (test-enforced); the research relay's `raster-sample`
  job installs `rasterio` and `pyproj` with `--only-binary :all:` and is unpinned, which is a known supply-chain gap.
* Dependabot configuration was added (`.github/dependabot.yml`) for `pip` and `github-actions` so updates are
  proposed for review; it applies nothing automatically.
* No secrets are committed; model files are never downloaded automatically.
