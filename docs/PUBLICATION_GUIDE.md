# Publication guide

The [complete handbook](../Errington_Complete_Gardening_Handbook.pdf) at the repository root
is the primary working reader edition. It is not approved for publication. Its current
page count, hash, and source-snapshot provenance are recorded in the
[release status](../reports/CURRENT_RELEASE_STATUS.md) and
[inventory](../reports/REPOSITORY_INVENTORY.json).

## Current PDF roles

The five root-level component PDFs are build inputs, not independent approved editions:

- `Errington_Gardening_Encyclopedia.pdf`
- `Errington_Monthly_Gardening_Guide.pdf`
- `Errington_Illustrated_Plant_Directory.pdf`
- `Errington_Botanical_Illustration_Collection.pdf`
- `Errington_Educational_Figure_Collection.pdf`

`Errington_Educational_Figure_Review.pdf`, `Errington_Image_Review_Checklist.pdf`, and
`reports/historical_review/CONTACT_SHEET.pdf` are internal review materials, not approved
reader editions. `Errington BC Zone 8a Planting Calendar.pdf` is supplied historical source
material; `Vegetable_Gardening_Encyclopedia_With_Sp.pdf` is a legacy or alternate publication
whose current publication status is unresolved. Neither is an approved Errington recommendation.

These are actual locations, not the proposed `publications/` layout. Moving a PDF requires
migrating its builder, validation, inventory, links, and hash-bound page-review records together.
See [build and release](BUILD_AND_RELEASE.md). Rendering or AI screening is not human review;
unapproved illustration candidates must remain out of reader-facing publications.
