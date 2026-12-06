# Dependency Audit

## Update 2026-12-06

`pip-audit 2.10.1` scanned `requirements.lock.txt` using its default PyPI advisory service.
The original lock's `mistune==3.1.3` produced 32 advisory entries (19 distinct IDs,
including duplicate entries). This is an advisory match, not a finding that the project is
exploitable. The dependency was updated to `3.4.0` in all three manifests; a repeat scan
reported **no known vulnerabilities** for the locked set at the time of the scan.
The rescanned lock SHA-256 is
`3be7da9ca82509b9d89d37214ba833ac24384192e2ae0ae836814ff679820839`.
This is a point-in-time dependency scan, not a security review or a guarantee against
unknown vulnerabilities. Repeat it as advisories and dependencies change.

## Historical snapshot: 2026-11-29

Python >=3.12. At that time, direct dependencies were pinned in `pyproject.toml`, `requirements.txt`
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
