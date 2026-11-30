# Historical image review package

Source: `archive/illustration-assets-c7bdbde` (annotated tag at commit
`c7bdbde9e5fc81c514a40decc7b9bfcdb1f00da5`), the immutable source of 70 candidate PNGs.
The [archive manifest](../reports/historical_review/ARCHIVE_MANIFEST.json) records its
checksums and retrieval commands. Images are read from git objects; they are never copied,
edited, or approved here.

Build or validate: `gardening illustrations references historical-review [--check]`
(fetches the commit by SHA if it is missing locally).

Outputs in `reports/historical_review/`:

- `CONTACT_SHEET.pdf`: all 70 images with ID, filename, hash, dimensions, filename-only suspected identity
  (labelled unverified), duplicate warnings, review status and note space; followed by full-size pages for the
  2 exact-duplicate groups and 7 near-duplicate pairs.
- `REVIEW_MANIFEST.csv`: one row per image. Separate decisions for identity, provenance, licence and
  publication suitability, all `UNRESOLVED` by default; creator, source and licence default to `UNKNOWN`.
- `records/IMG-HIST-NNN.json`: one record per image (hash, git blob, commit, size, duplicate links).

Rules: a decision requires a named human reviewer and an ISO date (bot names are rejected); `APPROVED`
requires identity, provenance and licence `ACCEPTED` and creator, source and licence recorded. Rebuilding keeps
human-entered values. Similarity scores and the earlier `ILLUSTRATION_BRANCH_REVIEW.csv` notes are not evidence
of identity or approval.
