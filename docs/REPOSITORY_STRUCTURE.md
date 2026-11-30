# Repository structure

This describes the current layout, not a completed file migration. The
[complete handbook](../Errington_Complete_Gardening_Handbook.pdf) is the primary working
reader edition. [Publication guide](PUBLICATION_GUIDE.md) distinguishes components, source,
and review PDFs.

| Location | Current purpose |
|---|---|
| Root calendar PDF and chart PNGs | Supplied evidence; protected by `SOURCE_SHA256SUMS.txt` |
| `plant_registry.csv`, `errington_calendar_entries.csv`, `ERRINGTON_CALENDAR_FULL_TEXT.md` | Protected registry and source transcription |
| Root `ERRINGTON_*.md` | Editorial sources and derived manuscript material |
| Root scripts | Build orchestration, tools, and compatibility entry points |
| `src/gardening/`, `tests/` | Python package and automated tests |
| `claims/`, `botanical_evidence/`, `research_evidence/`, `reference_tables/` | Research and source evidence, not automatic verification |
| `plant_illustrations/` | Manifests, references, concept candidates and review records; approval is separately gated |
| `educational_figures/` | Figure candidates, specifications and review records |
| `data/`, root derived CSV and JSON files | Structured registers and derived data |
| `field_journal/`, `fonts/`, `cover.png` | Publication design resources |
| `build/`, `reports/` | Render evidence and generated or historical audit records |
| `docs/`, `scripts/`, `.github/`, `comfyui/`, `notebooks/` | Guidance, tooling, workflows and supporting experiments |

`reports/REPOSITORY_MIGRATION_MANIFEST.csv` and `reports/REPOSITORY_INVENTORY.csv` are
historical migration baselines, not a list of completed moves or a live file inventory.
The current release inventory is `reports/REPOSITORY_INVENTORY.json`. Source files must
not move until their consumers, checksums, provenance, documentation, and tests are migrated
together; see [architecture](architecture/REPOSITORY_ARCHITECTURE.md).
