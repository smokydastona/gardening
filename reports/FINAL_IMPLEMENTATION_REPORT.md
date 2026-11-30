# Historical Implementation Report (interim — release decision NOT_READY)

Generated against `main` after commit `4af72c8`, 2026-11-29. The counts and test results below
describe that snapshot only. For current inventory, exact source commit, checksums, publication
page counts, and blockers, use `reports/REPOSITORY_INVENTORY.json`,
`reports/CURRENT_RELEASE_STATUS.md`, and `PUBLICATION_QA_REPORT.md`. This historical report
states measured facts; it does not treat file existence as completion.

## Executive summary

The repository has a working, tested source-integrity, calendar-audit, climate-audit, evidence-validation,
illustration-governance, free-GPU job-contract and PDF pipeline. It does **not** contain a verified encyclopedia:
no plant record is human-verified, no illustration is approved, no climate figure is garden-specific, and no
live image generation has occurred. **Release decision: NOT_READY.**

## Measured baseline (fresh commands, this session)

| Item | Value |
|---|---|
| Full test suite | 249 passed (`/tmp/venv/bin/python -m pytest -q`) |
| Plant registry records / stable IDs | 137 (validator: 137 records, 359 calendar entries, 13 claim records) |
| Calendar entries preserved / grouped needing review | 359 / 158 (180 flagged by mechanical audit, 0 reviewed, 0 verified) |
| Plants with verified profile / taxonomy / timing | 0 / 0 / 0 |
| Taxonomy records needing resolution | 15 |
| Plants lacking any claim-source row | 136 |
| Verification-audit blockers | 26 (0 structural errors) |
| Approved botanical illustrations | 0 of 137 |
| Recovered historical PNGs | 70 (68 unique hashes), none approved |
| Handbook PDF pages | 452 (page count is not a quality measure) |
| Workflows | 17, all actions SHA-pinned and permissions-scoped (enforced by tests) |
| Hardiness zone | Canadian 8a at the gazetteer point (official NRCan polygon layer); not human-approved |

## Release gates

| Gate | Status | Basis |
|---|---|---|
| A Source integrity | **PASS** | Checksums validated; 137/359 retained; recovery branch preserved |
| B Taxonomy | **BLOCKED** | 0 of 137 human-verified; 15 need species/cultivar resolution |
| C Horticulture | **BLOCKED** | 13 claim rows, none verified; 136 plants have no claim source |
| D Local accuracy | **PARTIAL** | Zone 8a sourced; frost/rainfall are station-level only; calendar 0/359 reviewed; ECCC 1991–2020 normals, PCIC, ClimateBC not retrieved |
| E Botanical illustrations | **BLOCKED** | 0 approved; pilot blocked on human taxonomy, morphology, diagnostic references; SDXL licence flags unset |
| F Educational figures | **PARTIAL** | Deterministic renderer and 57 candidate concepts exist; source and accuracy review not performed; all remain unapproved |
| G Editorial completeness | **FAILED** | Plant profiles are not plant-specific verified content; worked examples/handbook not re-reviewed this session |
| H Publication quality | **PARTIAL** | PDF builds; no full-page human visual review recorded |
| I Software quality | **PARTIAL** | 316 tests pass; dependency vulnerability scan not run (no network); no performance benchmark |
| J Reproducibility | **PARTIAL** | Deterministic build and lockfile exist; clean-checkout rebuild not repeated this session |
| K Documentation | **PARTIAL** | Current for climate/GPU/review package; some older reports are historical |

## Work completed in this engagement (all pushed to `main`)

Illustration hardening; evidence audit; reference catalogue; *Dicentra formosa* pilot (blocked); plan/registry
reconciliation; recovery branch `recovered/illustration-assets-c7bdbde` and 70-image review package;
free-GPU Kaggle/Colab job contract with CPU-only workflows (**mocked tests only**); 359-entry calendar audit;
climate/hardiness evidence audit with a research relay workflow.

The educational figure catalogue now contains 57 deterministic candidate specifications, including 21
additional diagrams in `extended_specs.json`. Their sources remain pending page-level review, and no
candidate is approved. This expansion updates the available visual teaching material; it does not complete
the larger illustration target or substitute for scientific and human visual review.

## Remaining externally dependent work

* Human verification of taxonomy and profiles for 137 plants; sources researched per claim.
* Human review of 70 recovered images and 16 historical candidates; licence review for queued photos.
* Setting SDXL licence flags (name/date) and running a Kaggle or Colab GPU session; botanical review of any output.
* Reviewing the 359 calendar entries against the PDF; providing garden elevation/microclimate.
* ECCC 1991–2020 normals, PCIC/ClimateBC outputs, and the BEC "13.1" version claim.
* Decision on 13 registry-only records and the hyacinth duplicate.

## Not done in this pass (stated, not hidden)

Repository reorganisation to the proposed target tree (deliberately not attempted; high regression risk, no
benefit until content is verified), plant research for 137 records, educational figure accuracy review,
worked-example re-verification, full-page visual QA, security scan, performance benchmarks, clean-checkout rebuild.
See `reports/TECHNICAL_DEBT_REGISTER.csv`.
