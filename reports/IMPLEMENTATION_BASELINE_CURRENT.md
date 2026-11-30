# Current implementation baseline

- **Generated:** 2026-11-30T14:43:49+00:00
- **Commit:** `c26213534af05b1fcdfddab1ef83e79f2cbac2f1` (copilot/production-readiness-20261130)
- **Worktree dirty at inventory:** True
- **Python:** `3.12.3`
- **Inventory ID:** `8901a17ce99e35b65c5c9dde59536631ac0e2826f0035aa042cbdb455faef9ee`
- **Source SHA-256 manifest:** `reports/REPOSITORY_INVENTORY.json` (`source_files_sha256`)

## Scope and verification

| Measure | Current count |
|---|---:|
| Plant registry records | 137 |
| Calendar source entries | 359 |
| Calendar review records | 359 |
| Claim evidence rows | 21 |
| Botanical evidence JSON files | 137 |
| Educational figures | 36 |
| Historical image review records | 70 |
| Approved botanical image assets | 0 |
| Approved educational figures | 0 |
| Approved historical images | 0 |

## PDF and visual-QA inventory

**11 PDFs; 1970 pages total; 1970 pages have a current, hash-verified 300-DPI preview; 0 visually inspected; 0 approved.**

AI-only anomaly screen: 1970 pages hash-bound to the current PDF and preview; 0 flagged for follow-up; 0 pages lack a valid AI screen. This does not count as human inspection or approval.

A `rendered` flag without an existing preview, matching SHA-256, recorded dimensions, and print-scale resolution is not counted as successfully rendered.

| PDF | Role | Pages | SHA-256 |
|---|---|---:|---|
| `Errington_Gardening_Encyclopedia.pdf` | component | 315 | `c2e2fb76a879ba9cdbb92e8424e7dc27d8a97b71547b3c004930e891114c9d85` |
| `Errington_Monthly_Gardening_Guide.pdf` | component | 44 | `e7b28eaa8cb5263db06da37908dcb3e1abdde5fc41c0fb0b62ca24b0e5c6a27c` |
| `Errington_Illustrated_Plant_Directory.pdf` | component | 156 | `8d54ad34eee98f131cd95be44770fc7706b1a61168486c6c702d1fc969b18ed0` |
| `Errington_Botanical_Illustration_Collection.pdf` | component | 140 | `5d655ada1828f9b65b7e65319e8ddf06ae1ff4eafe441dee4db763b483ea5b97` |
| `Errington_Educational_Figure_Collection.pdf` | component | 39 | `6bb1f77a5119b375f848e552107d38fc30c41b284d889dc18bc8eef143bd248e` |
| `Errington_Complete_Gardening_Handbook.pdf` | primary reader edition | 696 | `a630b9ecada4a26d401079164e3a3ca1383b92cbc8db3870d266e4f53e1c4b52` |
| `Errington_Educational_Figure_Review.pdf` | internal review artifact | 39 | `ff41145f542c6c7762b128ee245c9e3408e9250de8e7632943065911ec558152` |
| `Errington BC Zone 8a Planting Calendar.pdf` | historical source document; not a current recommendation | 89 | `12c570c5f225fa9dcfeba3af7f9b01a655acf86961341a58e8b89778d9860ca7` |
| `Errington_Image_Review_Checklist.pdf` | internal review artifact | 174 | `0c708b210931f0e20d0cf4742e7c9eb37f18783e92492fe4c8d0a010fbbe20e0` |
| `Vegetable_Gardening_Encyclopedia_With_Sp.pdf` | legacy/alternate publication; current publication status unresolved | 261 | `35aa5f9e536f0751da9850dce0e276f5c5205252627fbfe9109ebaf36acc23d9` |
| `reports/historical_review/CONTACT_SHEET.pdf` | internal review artifact | 17 | `0798f2f6a09156c9dda4c834831acb7250e29c54467acf61d82366a595dc747d` |

## Prior page-count discrepancy

The historical `reports/IMPLEMENTATION_BASELINE.md` recorded 1,940 pages at commit `0d3b9ef`. This inventory records 1970 pages across 11 tracked PDFs (+30 pages relative to that snapshot). Component PDFs and the combined reader edition are counted as separate deliverables, so their shared content is represented in each file's page count. The earlier total remains the count for its historical snapshot.

This file is generated from `reports/REPOSITORY_INVENTORY.json`; do not edit it manually.
