# Branch comparison (read-only)

Date: 2026-11-29. Method: `git fetch` then `git merge-base`, `git rev-list --count` and `git diff --stat`. Nothing was merged or modified.

| Branch | Tip | Relationship to `main` |
|---|---|---|
| `copilot/botanical-illustration-studio` | `f687abd` "Build evidence-gated illustration studio" (smokydastona, 2026-11-29) | **Ancestor of `main`**: 1 commit, merge-base = tip, 0 commits unique to the branch, `main` is 46 commits ahead |
| `recovered/illustration-assets-c7bdbde` | `c7bdbde` | Historical recovery only; shares no ancestor with `main`; never merged |

## Findings

1. Unique to the studio branch: no commits, no files.
2. Features on the studio branch absent from `main`: none; its whole content is already in `main`'s history.
3. Conflicts, regressions or obsolete work: none can arise, since `main` contains the branch.
4. Decision: **leave behind**. No merge, cherry-pick or rebuild is needed. The branch is retained and not deleted.

The recovery branch stays an immutable historical source: no merge, no image approved, per the earlier directive.
