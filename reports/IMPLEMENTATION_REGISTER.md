# Implementation register

> **Historical snapshot — 2026-11-29.** This register's dated counts and statements are
> retained as history and are not the current release status. Use the generated
> [repository inventory](REPOSITORY_INVENTORY.json), [current release status](CURRENT_RELEASE_STATUS.md),
> and root [current publication QA report](../PUBLICATION_QA_REPORT.md) for the latest branch,
> source commit, generation time, inventory ID, source hashes, publication counts, and blockers.

## Status snapshot — 2026-11-29 (counts refreshed; see the 2026-11-29 update at the end)

This register distinguishes working software from completed research and human approval.
Passing a software test does not establish botanical accuracy or publication readiness.

| Requirement area | Deliverable and current status | Verification evidence | Remaining work |
|---|---|---|---|
| Source integrity | Original calendar PDF, two chart images, 137 registry records, and 359 calendar transcriptions are retained with SHA-256 snapshots. | `SOURCE_SHA256SUMS.txt`; `validate_pipeline.py`; `test_pipeline_validation.py`; `data_model.py` | Compare every transcription row to the source PDF/charts; establish source authorship. |
| Plant registry | 137 stable-ID records and 137 evidence templates. Historical master plan contains 125 target entries; the difference is now documented (13 registry-only records, 2 repeated plan entries, 1 possible duplicate hyacinth pair) in `reports/PLAN_REGISTRY_RECONCILIATION.md` via `gardening reconcile-plan`; no record deleted or merged. | `validate_authoritative_registry`; `test_data_model_and_publications.py` | Reconcile identities, synonyms, cultivars, and categories; independently verify all claims. |
| Botanical research | 0 of 137 records have independently verified complete profiles; current statuses remain pending. | `PLANT_VERIFICATION_REPORT.md`; `plant_verification_register.csv` | Taxonomy and plant-specific morphology, cultivation, health, and regional evidence for every record. |
| Dimensioned verification | `gardening verify audit` emits deterministic JSON with separate plant and project statuses; current snapshot covers all 137 plants, 359 calendar entries, 21 claim-source records, and 36 figures. | `reports/VERIFICATION_AUDIT.json`; `tests/unit/test_verification_engine.py` | Add provider-specific taxonomy and source-monitoring integrations; capture claim excerpts, review events, climate evidence, and human decisions. |
| Taxonomy provider | Opt-in GBIF Species Match adapter supports per-plant or registry-wide candidate collection, bounded retries, rate limiting, 90-day caching, raw responses, alternatives, and response hashes. No new live query ran because DNS resolution is unavailable here. | `gardening research taxonomy --provider gbif`; `tests/unit/test_gbif_taxonomy.py`; `docs/RESEARCH_LIBRARY.md` | Run on an authorized network; review API terms, match alternatives, and every candidate against independent taxonomy authorities before recording evidence. |
| Calendar and climate | 359 source-linked entries; 8a/8b disagreement and April 15/October 15 source anchors remain unresolved. | `calendar_review.csv`; `CALENDAR_REVIEW_REPORT.md`; calendar tests | Human review of all entries and groups; authoritative climate and frost analysis; separate recommendations from transcription. |
| Plant illustrations | 137 local concept candidates generated; 0 approved. Separate branch has 70 valid PNGs, 68 unique image payloads, and visible cross-plant labels. | `ILLUSTRATION_AUDIT.md`; `plant_illustrations/concept_candidates/`; `test_illustration_pipeline.py` | Replace category concepts with species-specific evidence-reviewed art, resolve identities and rights, and complete individual human review. |
| Educational figure library | 36 concept figures generated with stable IDs, captions and accessibility text. | `educational_figures/figure_manifest.csv`; `Errington_Educational_Figure_Collection.pdf` | Attach authoritative sources and complete botanical/horticultural human review. |
| Worked instructions and complete chapters | 137 plant field entries and 18 worked examples are included in the supplement. | `ERRINGTON_COMPLETE_SUPPLEMENT.md`; rendered encyclopedia PDF | Fact-check profiles and examples, and complete all claim-level citations. |
| Publications | One reader-facing 454-page complete handbook combines five structurally validated component PDFs: encyclopedia (228 pages), monthly guide (25), plant directory (25), botanical collection (138), and figure collection (37). | `gardening build all`; `reports/CURRENT_RELEASE_STATUS.md`; `tests/integration/test_combined_pdf.py` | Complete botanical approval and editorial/print approval. |
| Visual QA | Current build passed structural PDF checks; page-by-page rendering and human print-size review were not rerun in this snapshot. | `render_publication.py`; `PUBLICATION_QA_REPORT.md` | Render every page and inspect clipping, legibility, overlap, accessibility, and design; complete human sign-off. |
| Build and CI | Current local run: 272 tests passed; CPU CI passed on hosted pull-request runs; auto-rebuild and push-triggered Build runs are action_required (maintainer approval pending, unverified); five component PDFs and the complete reader edition rebuilt and structurally validated. No hosted CI result is available for this increment. | `gardening test`; `gardening build all`; `.github/workflows/build-encyclopedia.yml` | Obtain a successful hosted CI run after push; review dependency/action supply-chain risk. |

## Release status

**NOT READY FOR PUBLICATION.** The repository has a working data and PDF pipeline, but it
does not yet satisfy the botanical research, local calendar review, illustration, educational
figure, complete content, or print-approval requirements. No human review or approval is
claimed by this register.

## Historical illustration-assets recovery

The original `illustration-assets` branch is no longer on the remote. Its last known commit,
`c7bdbde9e5fc81c514a40decc7b9bfcdb1f00da5`, is preserved unchanged at
`recovered/illustration-assets-c7bdbde` (historical recovery only; never merged into `main`).
It shares no common ancestor with `main`. 70 audited PNGs (68 unique SHA-256 values, two
exact-duplicate groups, seven near-duplicate pairs) are listed in
`reports/ILLUSTRATION_SIMILARITY_AUDIT.csv`. No image is approved; identity, creator, licence,
and permission remain unverified.

## Calendar and climate evidence audits

* Calendar audit: 359 entries, 180 flagged, 0 reviewed, 0 verified (`reports/calendar_audit/`).
* Climate audit (Phase C): station-level observed frost, precipitation and degree-day statistics
  (`reports/CLIMATE_EVIDENCE_AUDIT.md`). Zone 8a is supported by the official NRCan polygon layer (point-in-polygon at the gazetteer point;
  not human-approved; planthardiness.gc.ca unreachable, a technical limitation); BEC is CDFmm at the Errington gazetteer point but "v13.1" is unverified;
  ECCC 1991–2020 normals, PCIC and ClimateBC outputs were not retrieved. No manuscript or calendar
  text was changed because no figure is Errington-specific and verified.

## Update 2026-11-29 — corrections to earlier rows

Rows above were refreshed for counts only (tests 272, claims 21, handbook 454 pages). The BEC "v13.1 unverified" wording
in the Phase C note above is superseded by the table below.

| Area | Current state | Evidence |
|---|---|---|
| Claim-level verification | 7-category matrix, 137 reviewer packets, 21 claims; 0 plants Verified, 1 Disputed (arugula), 136 Unresolved. Pilot claims await human review. | `reports/PLANT_CLAIM_MATRIX.csv`, `claims/` |
| Arugula taxonomy | WFO, POWO and GBIF positions recorded; pending human adjudication. POWO not retrievable from the runner. | `claims/TAXON_ADJUDICATIONS.csv` |
| BEC | Edition 13.1 (2026-07-08) corroborated by BC Data Catalogue lineage; CDFmm recorded at the gazetteer point only; layer-to-13.1 link presumed. | `reports/BEC_CLASSIFICATION_REVIEW.md` |
| Zone 8a | Provisional editorial planning baseline; not independently human-verified. | `docs/CLIMATE_PUBLICATION_DECISIONS.md` |
| Climate | Station-level characterization; ECCC 1991–2020 normals not retrievable. | `reports/CLIMATE_CHARACTERIZATION.md` |
| Camas toxicity and lookalikes | Open retrieval gap; no claim made. | `reports/CAMAS_LOOKALIKE_TOXICITY_GAP.md` |
| Branches | `copilot/botanical-illustration-studio`, `recovered/illustration-assets-c7bdbde` and `ci/verify-cpu-ci-match` retained unmerged; 7 Dependabot branches unmerged. | `reports/BRANCH_COMPARISON.md` |

Not autonomously completable: human claim review, rights and illustration approval, live generation (only mocked tests ran),
maintainer approval of hosted runs, review of the 359 calendar entries, garden elevation. Status: NOT_READY.
