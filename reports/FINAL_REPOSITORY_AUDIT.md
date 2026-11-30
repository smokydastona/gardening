# Historical Repository Audit

Snapshot date: 2026-11-29, `main` at `4af72c8` plus its contemporaneous report commit. Its
counts and conclusions are historical. The current snapshot is generated at
`reports/REPOSITORY_INVENTORY.json`; see also `reports/CURRENT_RELEASE_STATUS.md` and
`PUBLICATION_QA_REPORT.md` for current source hashes, page counts, and blockers. Earlier audits
(`AUDIT_REPORT.md`, `reports/IMPLEMENTATION_BASELINE.md`, `reports/RESTRUCTURE_AUDIT.md`) remain
historical. Inventory of tracked files across refs: `reports/REPOSITORY_INVENTORY.csv`. Debt:
`reports/TECHNICAL_DEBT_REGISTER.csv`.

## Existing and working (test-verified, 249 tests)

Unified `gardening` CLI (validate, reconcile-plan, audit-calendar, audit-climate, test, verify, research, calendar,
illustrations, figures, edition, publish, reports, build); source-checksum validation; evidence schema validation;
three historical art styles; provider abstraction; candidate metadata and hash-bound approvals; free-GPU job
contract (mocked); historical review package; calendar and climate audits; 17 hardened workflows.

## Broken or incomplete

* No plant, taxonomy, timing or claim is human-verified; release decision NOT_READY.
* Pilot (*Dicentra formosa*) blocked by human verification, morphology and diagnostic references.
* No live generation; only mocked provider/GPU tests have run. SDXL licence flags are unset by design.
* 359 calendar entries unreviewed; 158 grouped entries; climate figures station-level.
* Educational figures: 36 concepts rendered deterministically; accuracy not reviewed; FIG-037+ absent.
* No full-page human visual QA recorded for the 452-page handbook PDF.

## Redundant or legacy

Root-level scripts (`build_*.py`, `validate_pipeline.py`, etc.) coexist with `src/gardening/` through compatibility
wrappers; consolidation is planned in `reports/REPOSITORY_MIGRATION_MANIFEST.csv`. Remote branches (`git ls-remote`): `main`, `recovered/illustration-assets-c7bdbde`
(at `c7bdbde`, unchanged, never merged) and `copilot/botanical-illustration-studio` (`f687abd`; an ancestor of `main`, nothing unique: see `reports/BRANCH_COMPARISON.md`).

## Security

SHA-pinned actions, scoped permissions, inputs via `env:`, no committed secrets. Not done: dependency
vulnerability scan (no network), review of the unpinned `rasterio`/`pyproj` install in the relay workflow.

## Missing

Separate PR-validation workflow with path filters, performance benchmarks, reader static site,
IP-Adapter/ControlNet, per-plant claim research, figure accuracy review.

## Not changed in this pass

No files were moved; the proposed target tree was not adopted because moving content before verification would
risk source hashes and the 137/359 invariants without delivering verified content.
