# Branch history and consolidation

## Live baseline before consolidation

The complete-history checkout and GitHub were refreshed on 2026-11-30. At the
start of consolidation there were 12 remote branches: `main`, nine Dependabot
branches, the CPU CI verification branch, and the historical illustration
recovery branch. `main` was at `82e8b0d26ab813a6047fca91638bbf5434e593a9`.
The machine-readable 14-ref snapshot (local main, remote refs, and archive tag)
is in `reports/historical/pre_consolidation/`.

| Branch | Tip | Behind / ahead of main | Unique commits | PR | Disposition |
|---|---|---:|---:|---:|---|
| `main` | `82e8b0d26ab8` | 0 / 0 | 0 | — | Canonical |
| `ci/verify-cpu-ci-match` | `f96ed8c2bfcc` | 51 / 1 | 1 | #13 | Closed; historical dispatch statement retained only with its scope limitation |
| `dependabot/github_actions/actions/checkout-7.0.1` | `d1000e8971df` | 49 / 1 | 1 | #4 | Integrated in main; PR closed as superseded |
| `dependabot/github_actions/actions/download-artifact-8.0.2` | `f418d29ac4b9` | 44 / 1 | 1 | #5 | Integrated in main; PR closed as superseded |
| `dependabot/github_actions/actions/setup-python-7.1.0` | `ce2176aecb0b` | 49 / 1 | 1 | #7 | Integrated in main; PR closed as superseded |
| `dependabot/github_actions/actions/upload-artifact-7.0.2` | `bd4e8a7770c6` | 44 / 1 | 1 | #6 | Integrated in main; PR closed as superseded |
| `dependabot/pip/charset-normalizer-3.5.3` | `143c96db1a8f` | 44 / 1 | 1 | #10 | Integrated in lockfile; PR closed as superseded |
| `dependabot/pip/pypdf-7.1.1` | `991334ee9ccb` | 44 / 1 | 1 | #11 | Integrated and PDF build validated; PR closed as superseded |
| `dependabot/pip/pytest-9.2.0` | `fe5f03e2c215` | 44 / 1 | 1 | #12 | Integrated and full tests passed; PR closed as superseded |
| `dependabot/pip/reportlab-5.1.2` | `44fe82aa7e80` | 44 / 1 | 1 | #8 | Integrated and PDF build validated; PR closed as superseded |
| `dependabot/pip/setuptools-84.2.1` | `12b9d717f216` | 44 / 1 | 1 | #9 | Integrated in build configuration; PR closed as superseded |
| `recovered/illustration-assets-c7bdbde` | `c7bdbde9e5fc` | 161 / 0 | 0 | — | Archived by annotated tag, verified, then branch retired |

The nine dependency update patches are included in main commit
`0937d91a71c08968c1ba7cad67c93dfc7b72bf3c`. The combined lock passed `pip
check`, the full test suite passed 312 tests, and all five components plus the
700-page handbook rebuilt. The PRs were closed without merging their stale
branch histories because their changes were applied together and validated on
main.

PRs #1, #2, #3, and #15 were previously merged. PR #14 was already closed. PRs
#4–#13 were closed after their unique changes were accounted for. There are no
open PRs.

## Final branch state

The GitHub branch list now contains only `main`. The local branch list also
contains only `main`; the archive is a tag, not a permanent branch. The
pre-consolidation inventory preserves the audited branch/file state and the
current inventory is in `reports/REPOSITORY_INVENTORY.csv`.

## Historical illustration archive

The annotated tag `archive/illustration-assets-c7bdbde` is published and points
to the exact historical commit
`c7bdbde9e5fc81c514a40decc7b9bfcdb1f00da5`. Its archive manifest and the
original image manifest were checked against Git: 70 records, 70 matching
SHA-256 hashes, 70 matching blob IDs, 68 distinct payloads, duplicate groups
`DUP-1` and `DUP-2`, seven near-duplicate candidate records, and zero
mismatches. Identity, rights, and publication status remain unresolved; zero
images are approved.

Retrieve the archive with:

```shell
git fetch origin tag archive/illustration-assets-c7bdbde
git ls-tree -r --name-only archive/illustration-assets-c7bdbde -- plant_illustrations/
git show archive/illustration-assets-c7bdbde:plant_illustrations/<path>
```

## CI verification

The unique change in PR #13 records an old successful workflow-dispatch run.
It does not prove that the pull-request path filters or current-commit CI
passed, so the existing main debt record remains explicit about that limit.
On implementation commit `0937d91a71c08968c1ba7cad67c93dfc7b72bf3c`, the
CPU CI, Build Encyclopedia, and Auto-rebuild workflows completed with
`action_required`; hosted CI is therefore **NOT VERIFIED**. The session token
could not inspect branch-protection settings (GitHub returned 403).
