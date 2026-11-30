# Branch audit and consolidation

Snapshot: 2026-11-30, `main` at `6f644db097eeb637319318d088ef00b28a0b43b5`.
These counts use complete Git ancestry after unshallowing the checkout; `behind/ahead`
compares each tip with that snapshot. Recheck remote tips and pull requests before acting.
An ancestor's history remains reachable from `main`, but this is not asset approval.

| Branch | Tip | Behind/ahead | Decision |
|---|---|---:|---|
| `main` | `6f644db097eeb637319318d088ef00b28a0b43b5` | 0/0 | Canonical |
| `ci/verify-cpu-ci-match` | `f96ed8c2bfcc23634eff19cdcb05ba2927a77d41` | 49/1 | Retain; PR #13 tests the PR path filter and remains open |
| `copilot/botanical-illustration-studio` | `f687abdea7ab0eead044038648c10267d460556e` | 96/0 | Retired after confirming the tip is an ancestor of main and no PR is open |
| `copilot/production-readiness-20261130` | `d90dd779ff22fec28d91065b5b9dde18b49b8296` | 4/0 | Retired after confirming ancestry and merged PR #15 |
| `dependabot/github_actions/actions/checkout-7.0.1` | `d1000e8971dfc9f45bd8e8b509183110110b5781` | 47/1 | Retain PR #4 pending integrated validation |
| `dependabot/github_actions/actions/download-artifact-8.0.2` | `f418d29ac4b9c03b120169956253f57d6395e828` | 42/1 | Retain PR #5 pending integrated validation |
| `dependabot/github_actions/actions/setup-python-7.1.0` | `ce2176aecb0b4e3a1a525a6c3c673ebea85d4a8d` | 47/1 | Retain PR #7 pending integrated validation |
| `dependabot/github_actions/actions/upload-artifact-7.0.2` | `bd4e8a7770c6ea2bc247d1406deab7505bcb1477` | 42/1 | Retain PR #6 pending integrated validation |
| `dependabot/pip/charset-normalizer-3.5.3` | `143c96db1a8fb385dbf91f4e7dc5e5fb30566db4` | 42/1 | Retain PR #10 pending integrated validation |
| `dependabot/pip/pypdf-7.1.1` | `991334ee9ccb4e01d2eb0cb5d432d2de0620ad76` | 42/1 | Retain PR #11 pending PDF/build compatibility validation |
| `dependabot/pip/pytest-9.2.0` | `fe5f03e2c2151116548a7da019a9b488a7dcc5e9` | 42/1 | Retain PR #12 pending integrated validation |
| `dependabot/pip/reportlab-5.1.2` | `44fe82aa7e803cd1afabdf30112bfa59233bceb2` | 42/1 | Retain PR #8 pending PDF/build compatibility validation |
| `dependabot/pip/setuptools-84.2.1` | `12b9d717f216858cf6ab51c61b2beed06f6aff77` | 42/1 | Retain PR #9 pending integrated validation |
| `recovered/illustration-assets-c7bdbde` | `c7bdbde9e5fc81c514a40decc7b9bfcdb1f00da5` | 159/0 | Retain as an explicit historical recovery reference |

PR #13 changes the technical-debt record to cite successful CPU workflow dispatch
`46229197659` on `3a9678f7476a06bd76fac63da112411983bc6694`. That historical success
does not establish that PR path filtering or CI on the current commit passed.
The current debt register records the dispatch result separately.

The historical illustration commit is an ancestor of `main`. The existing
[review package](HISTORICAL_IMAGE_REVIEW.md) validates 70 image records, 68 distinct byte
sequences, two duplicate groups and seven possible near-duplicate pairs. Identity, rights,
and approval remain unresolved. Keep its explicit recovery branch until asset preservation
and access are independently reconfirmed during consolidation.

The two merged Copilot branches were retired on 2026-11-30 with their expected tips
checked at deletion. Their commits remain reachable from `main`. The other 12 branches
in the snapshot remain, including the historical recovery branch.

No dependency update is integrated by this audit. Nine open dependency PRs each contain a
unique commit; review breaking changes and test the combined lock and publication build
before closing or retiring them. Historical PR #15 is already merged. The remaining
reorganization, migration manifest refresh, clean-checkout build and hosted CI validation
are outstanding; see [repository structure](REPOSITORY_STRUCTURE.md).
