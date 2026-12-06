# Current implementation baseline

- **Generated:** 2026-12-06T05:25:16+00:00
- **Commit:** `14d66cf557702a9040a8fea7b79fbf03cfd89ed5` (copilot/refresh-visual-qa-reports)
- **Worktree dirty at inventory:** True
- **Python:** `3.12.3`
- **Inventory ID:** `c6586d14b66a18a057ded93528317f762f80cc20e449635d2105f07acfb060ab`
- **Source SHA-256 manifest:** `reports/REPOSITORY_INVENTORY.json` (`source_files_sha256`)

## Scope and verification

| Measure | Current count |
|---|---:|
| Plant registry records | 137 |
| Calendar source entries | 359 |
| Calendar review records | 359 |
| Claim evidence rows | 23 |
| Botanical evidence JSON files | 137 |
| Educational figures | 57 |
| Historical image review records | 70 |
| Approved botanical image assets | 0 |
| Approved educational figures | 0 |
| Approved historical images | 0 |

## PDF and visual-QA inventory

**11 PDFs; 2621 pages total; 2621 pages have a current, hash-verified 300-DPI preview; 0 visually inspected; 0 approved.**

AI-only anomaly screen: 585 pages hash-bound to the current PDF and preview; 0 flagged for follow-up; 2036 pages lack a valid AI screen. This does not count as human inspection or approval.

A `rendered` flag without an existing preview, matching SHA-256, recorded dimensions, and print-scale resolution is not counted as successfully rendered.

| PDF | Role | Pages | SHA-256 |
|---|---|---:|---|
| `publications/components/Errington_Gardening_Encyclopedia.pdf` | component | 335 | `ee2ec581093d5be1fada230ecc097c80996c79c2cadbcc79bccf32152817814a` |
| `publications/components/Errington_Monthly_Gardening_Guide.pdf` | component | 44 | `e7b28eaa8cb5263db06da37908dcb3e1abdde5fc41c0fb0b62ca24b0e5c6a27c` |
| `publications/components/Errington_Illustrated_Plant_Directory.pdf` | component | 293 | `c8bdb5181eee47391b85241829830fbe9f303529930996f74da8479bc47b3676` |
| `publications/components/Errington_Botanical_Illustration_Collection.pdf` | component | 277 | `d526e11521d68404f844e3d5c3189adda892d6701b85d686c52a49ae1390dfed` |
| `publications/components/Errington_Educational_Figure_Collection.pdf` | component | 60 | `c901e7ec18126252fe685756f51af5fbb0911e2494def6cb79ba293129678891` |
| `Errington_Complete_Gardening_Handbook.pdf` | primary reader edition | 1011 | `fd464fc198ec3812dd0dba5f123576301791fed387dde39f85c07a5fbc48ee96` |
| `publications/review/Errington_Educational_Figure_Review.pdf` | internal review artifact | 60 | `6d0a539a4272394b3240f21f61f02b82e7636e4d5635911d8cb8ec7097e263b1` |
| `Errington BC Zone 8a Planting Calendar.pdf` | historical source document; not a current recommendation | 89 | `12c570c5f225fa9dcfeba3af7f9b01a655acf86961341a58e8b89778d9860ca7` |
| `publications/review/Errington_Image_Review_Checklist.pdf` | internal review artifact | 174 | `0c708b210931f0e20d0cf4742e7c9eb37f18783e92492fe4c8d0a010fbbe20e0` |
| `publications/historical/Vegetable_Gardening_Encyclopedia_With_Sp.pdf` | legacy/alternate publication; current publication status unresolved | 261 | `35aa5f9e536f0751da9850dce0e276f5c5205252627fbfe9109ebaf36acc23d9` |
| `reports/historical_review/CONTACT_SHEET.pdf` | internal review artifact | 17 | `0798f2f6a09156c9dda4c834831acb7250e29c54467acf61d82366a595dc747d` |

## Prior page-count discrepancy

The historical `reports/IMPLEMENTATION_BASELINE.md` recorded 1,940 pages at commit `0d3b9ef`. This inventory records 2621 pages across 11 tracked PDFs (+681 pages relative to that snapshot). Component PDFs and the combined reader edition are counted as separate deliverables, so their shared content is represented in each file's page count. The earlier total remains the count for its historical snapshot.

This file is generated from `reports/REPOSITORY_INVENTORY.json`; do not edit it manually.
