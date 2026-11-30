# Branch history and consolidation

## Live baseline before consolidation

This audit was refreshed from complete local history and GitHub on 2026-11-30.
There were 12 remote branches: `main`, nine Dependabot branches, the CPU CI
verification branch, and the historical illustration recovery branch. `main`
was at `82e8b0d26ab813a6047fca91638bbf5434e593a9`.

| Branch | Tip | Behind / ahead of main | Unique commits | PR | Review |
|---|---|---:|---:|---:|---|
| `main` | `82e8b0d26ab8` | 0 / 0 | 0 | — | Canonical branch |
| `ci/verify-cpu-ci-match` | `f96ed8c2bfcc` | 51 / 1 | 1 | #13 | Unique change records a historical workflow dispatch; it does not prove current PR path-filter behavior |
| `dependabot/github_actions/actions/checkout-7.0.1` | `d1000e8971df` | 49 / 1 | 1 | #4 | Update tested separately; integrate with the combined workflow set |
| `dependabot/github_actions/actions/download-artifact-8.0.2` | `f418d29ac4b9` | 44 / 1 | 1 | #5 | Update tested separately; integrate with the combined workflow set |
| `dependabot/github_actions/actions/setup-python-7.1.0` | `ce2176aecb0b` | 49 / 1 | 1 | #7 | Update tested separately; Python 3.12 remains the configured runtime |
| `dependabot/github_actions/actions/upload-artifact-7.0.2` | `bd4e8a7770c6` | 44 / 1 | 1 | #6 | Update tested separately; integrate with the combined workflow set |
| `dependabot/pip/charset-normalizer-3.5.3` | `143c96db1a8f` | 44 / 1 | 1 | #10 | Lockfile-only patch update |
| `dependabot/pip/pypdf-7.1.1` | `991334ee9ccb` | 44 / 1 | 1 | #11 | Requires combined PDF build and validation |
| `dependabot/pip/pytest-9.2.0` | `fe5f03e2c215` | 44 / 1 | 1 | #12 | Test-runner patch update |
| `dependabot/pip/reportlab-5.1.2` | `44fe82aa7e80` | 44 / 1 | 1 | #8 | Requires combined PDF build and validation |
| `dependabot/pip/setuptools-84.2.1` | `12b9d717f216` | 44 / 1 | 1 | #9 | Build-backend update |
| `recovered/illustration-assets-c7bdbde` | `c7bdbde9e5fc` | 161 / 0 | 0 | — | Historical commit is an ancestor of main; preserve through annotated archive tag |

PRs #1, #2, #3, and #15 were merged; #14 was closed; #4–#13 were open. The
nine Dependabot pull requests each contained one unique update commit. Their
individual checks are not a substitute for validating the combined lockfile,
workflow set, and publication build.

## Historical illustration archive

The annotated tag `archive/illustration-assets-c7bdbde` was published and
verified to point to the exact historical commit
`c7bdbde9e5fc81c514a40decc7b9bfcdb1f00da5`. Its archive manifest records 70
image records, 68 distinct payloads, both duplicate groups, seven near-duplicate
candidate records, 70 verified hashes and Git blob IDs, and zero mismatches.
Identity, rights, and publication approval remain unresolved; zero images are
approved. The branch must not be retired until this tag remains fetchable and
the local archive manifest and retrieval commands have been verified.

Retrieve the archive with:

```shell
git fetch origin tag archive/illustration-assets-c7bdbde
git ls-tree -r --name-only archive/illustration-assets-c7bdbde -- plant_illustrations/
git show archive/illustration-assets-c7bdbde:plant_illustrations/<path>
```

## CI verification

The `ci/verify-cpu-ci-match` branch's unique commit updates a historical
technical-debt row with a successful workflow-dispatch run. That run does not
establish that a pull request triggered CPU CI or that the current path filters
cover the required files. Main's current hosted workflow runs require external
action (`action_required`), so current-commit hosted CI is not verified. The
branch may be retired only after the workflow configuration has been checked and
the limitation is retained in the final report.

## Final consolidation record

Final branch/PR dispositions and commit identifiers are recorded after
consolidation. No branch deletion is authorized by this baseline report alone.
