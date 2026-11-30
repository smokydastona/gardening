# Final validation report

Validation was performed on the clean checkout of main commit
`78e38f62fb56960776ab3885da6e505c45fb479f`. This report is a documentation
commit after that tested source revision. The current report commit is discoverable
with `git rev-parse HEAD`.

| Area | Result | Evidence |
|---|---|---|
| Branch consolidation | PASS | Remote and local branch lists contain only `main`; archive is an annotated tag |
| Pull requests | PASS | No open PRs; nine dependency PRs and PR #13 were closed after their unique changes were accounted for |
| Historical illustration archive | PASS | Tag targets `c7bdbde9e5fc81c514a40decc7b9bfcdb1f00da5`; all 70 image hashes and Git blob IDs match |
| Source integrity | PASS | Seven protected source hashes match `SOURCE_SHA256SUMS.txt`; 137 plant and 359 calendar records retained |
| Clean-checkout test suite | PASS | 312 tests passed |
| Locked dependencies | PASS | Combined updates installed; `pip check` reported no broken requirements |
| Clean-checkout publication build | PASS | Five components and root handbook built; metadata, structure, bookmarks, and internal links validated |
| PDF links | PASS | 459 handbook internal links; zero broken links across active publications |
| Page renders | PASS | 1,978 / 1,978 pages have hash-valid renders at 300 DPI |
| Human visual inspection | NOT VERIFIED | 0 / 1,978 pages inspected by a human; rendering is not inspection |
| Markdown links | PASS | 126 local links checked; zero broken |
| Compilation and CLI smoke check | PASS | `compileall` and package CLI help completed successfully |
| Lint / formatting | PASS | Ruff lint and format checks pass for `src`, `scripts`, `tests`, and root build/entry scripts |
| Fresh dependency bootstrap | PASS | A new Python 3.12 venv installed the lockfile, passed `pip check`, and passed all 312 tests |
| Dependency graph | PASS | `reports/DEPENDENCY_GRAPH.json` records 3,415 nodes and Python, Markdown, and workflow references |
| Duplicate audit | PASS | `reports/REDUNDANCY_AUDIT.json` identifies exact duplicate payload/documentation groups without deleting source or historical evidence |
| Hosted CI | BLOCKED | CPU CI run `46478190014`, Build Encyclopedia run `46478190078`, and Auto-rebuild run `46478190045` completed as `action_required` on commit `78e38f6`; no successful hosted run is attested |
| Full target-directory migration | PARTIAL | Publication PDFs were organized; root source, editorial, data, and compatibility files remain in their current paths |

## Publication results

The primary reader edition remains at
`Errington_Complete_Gardening_Handbook.pdf` (700 pages; SHA-256
`be0781b47e794bca280e5b6b05d9b68903ccec5e460427b685647e5828af3ad4`). The
five component PDFs are under `publications/components/`; review and historical
editions are separately classified. The machine-readable register contains 11
PDF records with role, version, build date, source commit, checksum, page count,
metadata and structure checks, render evidence, human inspection, and approval
state.

The release decision remains **NOT READY**. No scientific, rights, human-review,
or publication approval was inferred from a successful software build.

## Repository and history results

The inventory generated for the tested commit contains 3 refs (local `main`,
`origin/main`, and the archive tag) and records 3,412 tracked files. A separate pre-consolidation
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
