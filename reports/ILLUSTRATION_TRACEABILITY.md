# Illustration implementation inventory and traceability

## Initial inventory

Reconnaissance started from `main` at `52cd039` with a clean worktree. The historical
illustration commit `c7bdbde9e5fc81c514a40decc7b9bfcdb1f00da5` was fetched for review; it
was not merged.

| Area | Initial inventory |
|---|---|
| Plants | 137 stable registry records; 137 generic category-silhouette concept candidates; 0 evidence-eligible plants; 0 approved botanical plates |
| Educational figures | 36 stable concepts; prior PNGs repeated a generic radial graphic; only one incomplete diagram spec; no source references |
| Historical branch | 70 image files; 68 unique SHA-256 contents; 2 exact-duplicate groups and 7 near-duplicate pairs; all identity, provenance, licence and publication decisions unresolved |
| Worked teaching examples | 18 existing examples; calculations and local recommendations were not independently re-audited in this implementation |
| Source data | 359 planting-calendar entries across 12 months; existing source-integrity checks retained |
| Generation pipeline | Existing OpenAI, Gemini and ComfyUI adapters; all 137 plant dossiers fail the evidence gate; no generation credentials or ComfyUI endpoint configured |

## Requirement-to-implementation matrix

| Requirement | Implemented artifact or evidence | Current result |
|---|---|---|
| Preserve plant IDs and account for every plant | `plant_registry.csv`, `reports/BOTANICAL_EVIDENCE_VALIDATION.csv`, illustration manifests | 137/137 IDs retained. 0/137 species-specific production plates are evidence-eligible; existing silhouettes are not counted as plates. |
| Produce actual educational figures | `educational_figures/diagrams/specs/production_specs.json`, `src/gardening/figures/diagrams.py`, 36 PNG masters and JSON sidecars | 36/36 distinct technical candidates rendered at 2400 × 1600 and 300 DPI. 36/36 have stable IDs, captions, alt text, chapter mapping, source records and SHA-256 provenance. |
| Establish figure evidence and scientific accuracy | Per-figure source records, `gardening figures validate`, asset audit | 36/36 source records point to authoritative or extension references discovered in search results; 0/36 source pages were opened for direct review because network fetch failed. All figures remain candidates and require source and scientific review. |
| Show worked examples accurately | Existing 18 examples and figure `FIG-024` spacing example | The spacing diagram independently distinguishes four intervals from up to five endpoint-inclusive positions. The other existing worked examples were not independently recalculated in this pass. |
| Review the historical 70-image branch | `reports/historical_review/REVIEW_MANIFEST.csv`, 70 per-image JSON records, contact sheet and `reports/ILLUSTRATION_BRANCH_REVIEW.csv` | All 70 are inventoried with hashes and per-image notes. On 2026-11-30 the owner stated that all 70 historical images are owned by them. This is not a botanical approval or a completed per-image provenance and intended-use review. No historical image was imported or approved. |
| Improve generation and recovery | Existing provider registry, evidence gate and candidate-only workflows | Existing OpenAI/Gemini/ComfyUI support was retained. No plant batch was run: evidence eligibility is 0/137, and this environment has no provider credentials or configured ComfyUI endpoint. |
| Validate metadata and candidate integrity | `src/gardening/assets.py`, figure sidecars and manifest | Automated checks cover valid PNG data, dimensions, DPI metadata, matching hashes/IDs/sources, required sidecar fields, source-review state and publication eligibility. Search-result citations cannot satisfy page-level review. |
| Integrate eligible artwork without false approval | `publications/review/Errington_Educational_Figure_Review.pdf`; existing five-volume reader build | A separate 39-page review packet contains all 36 actual diagrams. It is not included in the reader edition. The reader-facing figure collection still withholds all candidates; 0 figures and 0 plant plates are publication-eligible. |
| Rebuild and regression-test | `build_all.py`, publication PDFs, unit and integration tests | The build completed successfully and the complete test suite passed (284 tests). The release decision remains `NOT_READY`. |
| Perform visual publication QA | Rendered figure contact sheets and selected full-size figure inspections | All 36 candidate diagrams were visually inspected in high-resolution sheets; spacing and frost-cover figures were also checked full-size. Full-page visual inspection of the 681-page reader edition remains outstanding. |
| Document production and release limits | `docs/FIGURE_PRODUCTION.md`, `docs/ILLUSTRATION_PIPELINE.md`, `docs/BUILD_AND_RELEASE.md`, `README.md` | Commands, source-review limits, review-packet separation, candidate status and outstanding gates are documented. |
| Preserve independent approval | Candidate sidecars and reader publication gates | 0/36 educational figures and 0/137 plant illustrations are approved. No reviewer identity or sign-off was fabricated. |

## Blocking conditions

The plant-plate target is not complete. All 137 plant IDs fail the current evidence gate:
accepted taxon and authority, diagnostic morphology, named human verification, independent
source evidence, licensed reference photographs and rights records are incomplete. A
provider request would not resolve those scientific or rights gaps; no provider credentials
or local ComfyUI endpoint are configured either.

The 36 educational diagrams are actual candidate outputs, not approved educational artwork.
Their source URLs and claims are carried into each sidecar and the separate PDF, but the
source pages were not directly reviewed and no qualified human review is recorded. Keep the
review packet separate from the reader edition until those gates are satisfied.

## 2026-11-30 visual expansion

The original 36 specifications and stable IDs are unchanged. A separate
`educational_figures/diagrams/specs/extended_specs.json` adds FIG-037 through FIG-057:
21 deterministic candidates for microclimate observation, site planning, soil and water
checks, seedling and transplant workflows, recordkeeping, compost, pest observation,
pollinator habitat and harvest cues. New diagrams are placed beside related Core and
Grower's Handbook topics and are explicitly labeled as candidates in the working PDF.

The current total is 57 educational figure candidates. All 57 remain source-review pending
and unapproved; this update does not fulfill the independent source verification, scientific
accuracy, expert review, or 600–900-visual production target in the supplied editorial plan.

The full historical-image review, worked-example recalculation, remaining botanical research,
and full-book page-by-page visual QA also remain outstanding. See
`reports/CURRENT_RELEASE_STATUS.md` for the broader publication decision.
