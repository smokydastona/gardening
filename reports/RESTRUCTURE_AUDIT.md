# Repository restructuring baseline

- Main head: `47889bd0a04ceeeba76e45ca5dbbdc39fc5a5391`.
- Historical illustration archive commit: `ce47f59b06520c3008ecded93926f2cca5a2f0cb`.
- Merge base: `c7bdbde9e5fc81c514a40decc7b9bfcdb1f00da5`.
- Main-only commits since merge base: 166; archive-only commits: 0.
- Available tags: 1 (`tags/archive/illustration-assets-c7bdbde`).
- Pull request state is maintained in `docs/BRANCH_HISTORY_AND_CONSOLIDATION.md`; this local inventory does not query GitHub.
- Main tree: 3415 tracked files; archive tree: 122 tracked files.
- Historical plant-image archive: 70 image files, 68 distinct SHA-256 payloads.
- The inventory includes inferred tracked directories, Git blob IDs, file sizes, SHA-256 hashes, duplicate-path candidates, and last modification dates visible in the locally fetched Git history. It excludes untracked files and ignored environments/build outputs.
- Perceptual-hash screening found 3 possible near-duplicate pairs at Hamming distance ≤5; these are not identity findings.

## Branch decision

`main` is the canonical implementation. The historical illustration commit is preserved by an annotated archive tag; its artwork is not safe to merge wholesale.
Its 70 plant images remain recoverable from the tagged Git objects. Existing per-image review records identify 68 unique payloads, duplicate pairs, nine filename/registry mismatches, and cross-plant labels. Because the image set is approximately 249 MB and remains unapproved, binary import is deferred; the tag and checksummed migration manifest preserve access without bloating `main` or bypassing review.

## Migration files

- `reports/REPOSITORY_INVENTORY.csv` — file and inferred-directory inventory by ref.
- `reports/REPOSITORY_MIGRATION_MANIFEST.csv` — per-path comparison, proposed destination, disposition, and human-review flag.
- `reports/ILLUSTRATION_BRANCH_REVIEW.csv` — existing per-image review record.
- `reports/ILLUSTRATION_SIMILARITY_AUDIT.csv` — per-image perceptual hash and near-duplicate candidates for human inspection.

The local repository was unshallowed before computing ancestry. The archive tag points to the verified historical commit and preserves access if its source branch is retired.
