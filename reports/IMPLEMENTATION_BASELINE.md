# Errington Gardening Encyclopedia — Implementation Baseline

**Baseline date:** 2026-11-22
**Repository revision at baseline:** `a634118`
**Baseline release state:** **NOT READY**

## Repository structure

The repository contains source PDFs and chart images, generated Markdown and CSV records,
Python build and validation scripts, a 101-page working PDF, reportlab fonts, pytest tests,
GitHub Actions workflows, botanical evidence templates, and an illustration review system.

## Existing deliverables

| Deliverable | Actual state |
|---|---|
| `Errington_Gardening_Encyclopedia.pdf` | 101-page working/pre-review build |
| `ERRINGTON_GARDENING_ENCYCLOPEDIA_MANUSCRIPT.md` | Editorial manuscript |
| `ERRINGTON_MONTHLY_REFERENCE.md` | Month-grouped source transcription |
| `ERRINGTON_PLANT_CATALOG.md` | 137 registry records |
| `plant_registry.csv` | Initially lacked stable IDs; now gains `plant_id` |
| `errington_calendar_entries.csv` | 359 source-transcription rows |
| `botanical_evidence/` | 137 unverified templates |
| `plant_illustrations/` | 0 approved images; pending workflow only |

## Record and verification counts

| Measure | Count |
|---|---:|
| Plant records | 137 |
| Calendar entries | 359 |
| Calendar months | 12 |
| Approved illustrations | 0 |
| Verified taxonomy records | 0 |
| Individually reviewed profiles | 0 |
| Claim-level source records | 2 for Arugula identity; all other claims remain unreconciled |

No duplicate stable IDs or duplicate plant display names were present at baseline.
No duplicate calendar entry keys were present.

## Build and test baseline

The repository initially used two main workflows and 37 pytest tests. The baseline
`validate_pipeline.py` and test suite passed using `.venv/bin/python` with the pinned
dependencies. It was not sufficient to establish botanical, horticultural, or publication
correctness.

Initial discrepancies:

1. The README and reports described a working/publication system, but botanical and local
   evidence remained unverified.
2. The build generated only the complete encyclopedia PDF.
3. Stable plant IDs were generated mechanically and did not exist as a first-class registry field.
4. Claim-level evidence and an explicit climate evidence model were absent.
5. The illustration branch assets were not deterministic build dependencies.
6. The 8a/8b zone conflict and April 15/October 15 frost anchors were not independently resolved.
7. No automated release decision separated software, data, botanical, climate, calendar,
   illustration, layout, build, and CI states.

## Critical unresolved evidence

- 137 plant identities and profiles lack independent claim-level review.
- 359 calendar rows remain source transcriptions, not verified recommendations.
- 8a and 8b refer to source/chart statements that require local evidence resolution.
- Frost dates and 183-day frost-free period were not independently established.
- 70 separate-branch images lack verified subject, license, attribution, and review history.
- Human visual sign-off for every PDF page is still external.

## Publication-readiness implementation baseline — 2026-11-30

Before the current publication-readiness changes:

- Commit: `f7b3805f27fc5cc4a73bb9a2d5307fb927ae50c7` (`main`, matching `origin/main`); worktree clean.
- Repository inventory: 1,408 tracked files, 19 workflow files, and 26 test files.
- Scope: 137 plants, 359 calendar entries, 36 educational figures, 137 plant illustration concepts, and 70 historical illustration files.
- Approval state: 0 plants/taxonomies independently verified, 0 figures approved, 0 plant plates approved, 0 historical asset decisions resolved, and 0 calendar entries verified.
- The previous visual-QA register had 1,039 `NOT_VERIFIED` pages and stale PDF hashes/page counts for five of six reader PDFs. No PDF had complete human page-by-page print approval.
- Last known full local test result was 288 passed on the parent revision; it was not rerun at `f7b3805`.
- Latest hosted Auto-rebuild and Build Encyclopedia runs on this commit were completed with `action_required` and zero jobs (runs `46339763963` and `46339763966`).
- Ten pull requests were open at inspection: dependency updates #4-#12 and CPU-CI path-filter test #13. Main branch protection was reported disabled.

| Reader PDF at baseline | Pages | SHA-256 |
|---|---:|---|
| `Errington_Complete_Gardening_Handbook.pdf` | 681 | `db0dfb1ea3783ed9544e6f42a45041d438015986b1b5f8c7d6f9e835523f5eee` |
| `Errington_Gardening_Encyclopedia.pdf` | 300 | `27cf5a4c1a29a41dc8d7d751231ae9d4c4de61c31aa226ecc92c13f21a9cfddc` |
| `Errington_Monthly_Gardening_Guide.pdf` | 44 | `e7b28eaa8cb5263db06da37908dcb3e1abdde5fc41c0fb0b62ca24b0e5c6a27c` |
| `Errington_Illustrated_Plant_Directory.pdf` | 156 | `8d54ad34eee98f131cd95be44770fc7706b1a61168486c6c702d1fc969b18ed0` |
| `Errington_Botanical_Illustration_Collection.pdf` | 140 | `5d655ada1828f9b65b7e65319e8ddf06ae1ff4eafe441dee4db763b483ea5b97` |
| `Errington_Educational_Figure_Collection.pdf` | 39 | `6bb1f77a5119b375f848e552107d38fc30c41b284d889dc18bc8eef143bd248e` |

`Errington_Educational_Figure_Review.pdf` was an internal review artifact rather than a reader PDF; its baseline SHA-256 was `84d768ccd92f90faadfdf6610615a2b508607c19b4d9f3396475119951830dee`.

## Follow-up audit response — 2026-11-30

The current checkout contains 11 tracked PDF files, not only the six reader PDFs and the
figure-review package. The refreshed `reports/PAGE_VISUAL_QA.json` explicitly inventories all
11: five reader components, the combined handbook, the current source calendar PDF, the image
review checklist, the legacy/alternate vegetable encyclopedia, the educational-figure review
package, and the historical illustration contact sheet. Total: 1,940 pages, 0 inspected,
0 approved. Each record includes its current SHA-256 and per-page MediaBox dimensions.

The source calendar PDF has malformed creation-date metadata; the inventory records this as
`INVALID_PDF_METADATA` rather than failing or inventing a generation date. The legacy
vegetable encyclopedia remains an unresolved alternate edition and is included rather than
silently omitted.

The review tooling now preserves existing calendar decisions when regenerating mechanical
audits, checks every tracked PDF has a role, and requires a real 300-DPI-or-larger preview
before a PDF page can pass its programmatic QA gate. A hosted-CI audit command requires CPU
CI, Build Encyclopedia, and Auto-rebuild deliverables to have successful, non-empty jobs for
the current clean `main` commit; `action_required` and zero-job runs fail. CPU CI now triggers
on pushes to `main`. None of these safeguards substitute for independent subject-matter,
rights, or page-level human review.

The current local suite passes 302 tests. The latest hosted Build Encyclopedia and
Auto-rebuild runs on baseline `ee33a8248844b8600efa85a02b7d5332b2d99e31` both completed
with `action_required` and zero jobs; those are not passes. This worktree's subsequent changes
have no hosted run yet. The new `gardening audit-hosted-ci --require-ready` command requires
all three configured workflows to finish successfully for the exact clean `main` commit before
CI evidence is accepted.
