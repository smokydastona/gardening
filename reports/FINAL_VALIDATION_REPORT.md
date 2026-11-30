# Final validation report

Validation was performed against source commit
`1043d9d46173bd1882f626bb83201f48383876cc`. The publication build and all
generated reports were refreshed from that revision; page renders remain
uninspected evidence, not approval.

| Area | Result | Evidence |
|---|---|---|
| Branch consolidation | PASS | Remote and local branch lists contain only `main`; archive is an annotated tag |
| Pull requests | PASS | No open PRs; nine dependency PRs and PR #13 were closed after their unique changes were accounted for |
| Historical illustration archive | PASS | Tag targets `c7bdbde9e5fc81c514a40decc7b9bfcdb1f00da5`; all 70 image hashes and Git blob IDs match |
| Source integrity | PASS | Seven protected source hashes match `SOURCE_SHA256SUMS.txt`; 137 plant and 359 calendar records retained |
| Test suite | PASS | 315 tests passed |
| Locked dependencies | PASS | Combined updates installed; `pip check` reported no broken requirements |
| Publication build | PASS | Five components and root handbook rebuilt; metadata, structure, bookmarks, and internal links validated |
| PDF links | PASS | 459 handbook internal links; zero broken links across active publications |
| Page renders | PASS | 1,970 / 1,970 pages have hash-valid renders at 300 DPI |
| Human visual inspection | NOT VERIFIED | 0 / 1,970 pages inspected by a human; rendering is not inspection |
| Markdown links | PASS | 126 local links checked; zero broken |
| Compilation and CLI smoke check | PASS | `compileall` and package CLI help completed successfully |
| Lint / formatting | PASS | Ruff lint and format checks pass for `src`, `scripts`, `tests`, and root build/entry scripts |
| Fresh dependency bootstrap | PASS | A new Python 3.12 venv installed the lockfile, passed `pip check`, and passed all 312 tests |
| Dependency graph | PASS | `reports/DEPENDENCY_GRAPH.json` records 3,421 nodes and Python, Markdown, and workflow references |
| Duplicate audit | PASS | `reports/REDUNDANCY_AUDIT.json` identifies exact duplicate payload/documentation groups without deleting source or historical evidence |
| Hosted CI | BLOCKED | CPU CI run `46490053257`, Build Encyclopedia run `46490053363`, and Auto-rebuild run `46490053326` returned `action_required` on commit `2a3fa67fc058b0f4e017d6829584448af3074850`; no successful hosted run is attested |
| Full target-directory migration | PARTIAL | Publication PDFs were organized; root source, editorial, data, and compatibility files remain in their current paths |

## Publication results

The primary reader edition remains at
`Errington_Complete_Gardening_Handbook.pdf` (696 pages; SHA-256
`7d91e4ff570a055ae8855d7a68fd6efb4e2d124eec9db8581c1eb6959d4c42eb`). The
five component PDFs are under `publications/components/`; review and historical
editions are separately classified. The machine-readable register contains 11
PDF records with role, version, build date, source commit, checksum, page count,
metadata and structure checks, render evidence, human inspection, and approval
state.

The editorial readability pass consolidates calendar-wide timing caveats, replaces
repeated grouped-entry prose with a keyed marker, and presents the three independent
plant-review states on one line. It changes no verification or approval state.

The release decision remains **NOT READY**. No scientific, rights, human-review,
or publication approval was inferred from a successful software build.

## Repository and history results

The inventory generated for the tested commit contains 3 refs (local `main`,
`origin/main`, and the archive tag) and records 3,421 tracked files. A separate pre-consolidation
inventory preserves all 12 original remote branches and the archival ref. The
migration manifest includes path, content hashes, comparison, destination,
disposition, and human-review flag; it is not a complete consumer/dependency
reference graph.

Eight publication PDFs were moved or reclassified: five components, two review
editions, and one legacy/alternate edition. No historical image records or
duplicate groups were removed. The two exact duplicate groups and seven
near-duplicate candidate records remain in the archive evidence.

## Outstanding blockers

See [OUTSTANDING_BLOCKERS.md](OUTSTANDING_BLOCKERS.md) for the unresolved
scientific, editorial, visual-review, CI, and repository-migration work.
