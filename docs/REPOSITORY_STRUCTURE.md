# Repository structure

This document describes the current checked-in layout. It does not claim that every
proposed migration has been completed. The root handbook location is intentional so readers
can find and download the primary edition immediately.

| Location | Current purpose |
|---|---|
| `README.md`, `Errington_Complete_Gardening_Handbook.pdf` | Project landing page and primary working reader edition |
| Root `ERRINGTON_*.md` and related manuscripts | Editorial source material and source transcription |
| Root calendar PDF, chart images, CSV/JSON registers | Protected source artifacts and working authoritative records; checksums are in `SOURCE_SHA256SUMS.txt` |
| `claims/`, `botanical_evidence/`, `research_evidence/`, `reference_tables/` | Claim sources and retained research evidence; not automatic verification |
| `plant_illustrations/`, `educational_figures/` | Artwork candidates, manifests, provenance, and review state |
| `publications/components/` | Five generated component PDFs used to assemble and validate the handbook |
| `publications/review/`, `publications/historical/`, `publications/manifests/` | Internal review editions, legacy publications, and the machine-readable publication register |
| `src/gardening/`, root Python wrappers, `build_all.py` | Python package, compatible entry points, and full build orchestration |
| `scripts/`, `tests/` | Migration/validation tools and unit/integration tests |
| `.github/workflows/` | CI and repository automation |
| `docs/`, `reports/` | Current guidance, historical audits, generated release evidence, and review records |
| `build/` | Tracked, generated publication-page previews used as hash-bound visual-QA evidence |
| `data/` | Supporting structured evidence, including local climate records |
| `reports/DEPENDENCY_GRAPH.json`, `reports/DUPLICATE_FILES.csv`, `reports/REDUNDANCY_AUDIT.json` | Machine-readable dependency and exact-payload audit evidence |

Source artifacts and structured registers remain at the repository root where existing
validators and provenance records use those repository-relative paths. Relocation must
update those consumers together and preserve original checksums, stable identifiers, hashes,
review decisions, and provenance. The current
[`reports/REPOSITORY_MIGRATION_MANIFEST.csv`](../reports/REPOSITORY_MIGRATION_MANIFEST.csv)
compares the main tree with the tagged historical illustration archive. The pre-consolidation
branch snapshot is retained in
[`reports/historical/pre_consolidation/`](../reports/historical/pre_consolidation/).
Neither inventory claims that root-level source, editorial, or data files have been migrated.
The live file and publication inventories are
[`reports/REPOSITORY_INVENTORY.json`](../reports/REPOSITORY_INVENTORY.json) and
[`publications/manifests/PUBLICATION_REGISTER.json`](../publications/manifests/PUBLICATION_REGISTER.json).

Never infer scientific verification, artwork approval, or publication readiness from a
successful build or from a file being present in a particular directory.
