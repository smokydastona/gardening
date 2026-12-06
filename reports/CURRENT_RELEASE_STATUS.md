# Current release status

**Release decision: NOT READY FOR PUBLICATION.** This report reads current source, verification, asset, and PDF records. It does not treat populated fields or generated artwork as independent verification or approval.

Regenerate with `python generate_release_status.py`.
Repository inventory: `reports/REPOSITORY_INVENTORY.json` (ID `c6586d14b66a18a057ded93528317f762f80cc20e449635d2105f07acfb060ab`, generated 2026-12-06T05:25:16+00:00; branch `copilot/refresh-visual-qa-reports`; source commit `14d66cf557702a9040a8fea7b79fbf03cfd89ed5`). Source SHA-256 values are listed in the machine-readable inventory.
Current scope inventory: 137 plants, 359 calendar entries, 57 educational figures, 70 historical images, 11 tracked publications and 2621 PDF pages. Valid current 300-DPI renders: 2621; human-inspected: 0; AI-screened: 585 (0 flagged; 2036 without valid AI screening). AI screening is not human inspection or publication approval.

## Source and scope

- Source checksum and authoritative registry validation: **PASS**.
- Registry validator: `{'plant_records': 137, 'calendar_entries': 359, 'claim_records': 23}`.
- Historical plan: 125 category entries map to 123 distinct registry records; 2 repeated category entries are retained.
- 4 explicit plural-form name matches are used; these are common-name inventory matches, not taxonomic conclusions.
- 137 registry records are retained; 14 are additional to the distinct historical-plan names. See `reports/PLANT_SCOPE_RECONCILIATION.csv`.
- Calendar source entries retained: 359; grouped entries still marked for review: 158.
- Profiles not explicitly verified: 137; taxonomy records explicitly marked `requires-resolution`: 15.
- Plants without any claim-source row: 131; claim rows not marked verified: 23.

## Research and human verification

- Plant verification records: 137; profile states: `{'pending-verification': 137}`; taxonomy states: `{'pending-verification': 122, 'requires-resolution': 15}`; timing states: `{'pending-verification': 94, 'source-record-exists-not-reviewed': 43}`.
- Records explicitly marked verified in the plant register: 0 profiles, 0 taxonomies, and 0 local timings.
- Claim-source rows: 23; evidence states: `{'conflicting-evidence': 6, 'source-transcribed': 17}`. A source row is not a verified profile.
- Canadian Plant Hardiness Zone 8a is documented as the provisional regional planning baseline; ECCC 1991–2020 normals, property-level conditions, and safe frost-date recommendations remain unverified. See `docs/CLIMATE_PUBLICATION_DECISIONS.md`.
- Deterministic verification snapshot: **CURRENT**; decision **NOT_READY** for 137 plants and 359 calendar entries.
- Claim evidence extracts or source locations recorded: 21 of 23; current claim statuses: `{'CONFLICTING_EVIDENCE': 6, 'REQUIRES_HUMAN_REVIEW': 17}`.
- Verification audit blockers: 26; structural errors: 0. See `reports/VERIFICATION_AUDIT.json`.
- Calendar entry-level review register: 359 records; 0 verified, 0 corrected, 0 rejected, 359 unresolved, 0 approved for publication. Missing source evidence: 359; unverified plant identities: 359; release-ready: False.
- Current PDF visual QA inventory: 11 publications and 2621 pages; 2621 rendered previews hash-verified; 0 pages inspected. Hash/page snapshot errors: 0; release-ready: False.

## Assets and publications

- Plant concept candidates: 137 manifest rows; 137 hashes match; 0 missing or mismatched files/hashes; 0 repeated file hashes.
- Plant artwork manifest: 137 expected asset files are marked missing; 137 registry entries lack an approved illustration.
- Plant illustration assets explicitly marked approved in the asset manifest: 0.
- Educational figures: 57 manifest rows; 57 hashes match; 0 missing or mismatched files/hashes; 0 repeated file hashes; 0 marked approved.
- Educational figures without recorded source references: 0.
- Export-format completeness beyond the PNG files declared by current manifests is not assessable; required per-asset export formats are not recorded.

PDF publication-set structural validation: **PASS** (The complete reader edition and 5 component PDFs passed structural and metadata checks.)

| PDF role | Current file check |
|---|---|
| Validated component / build input | `publications/components/Errington_Gardening_Encyclopedia.pdf` — Present; 335 pages |
| Validated component / build input | `publications/components/Errington_Monthly_Gardening_Guide.pdf` — Present; 44 pages |
| Validated component / build input | `publications/components/Errington_Illustrated_Plant_Directory.pdf` — Present; 293 pages |
| Validated component / build input | `publications/components/Errington_Botanical_Illustration_Collection.pdf` — Present; 277 pages |
| Validated component / build input | `publications/components/Errington_Educational_Figure_Collection.pdf` — Present; 60 pages |
| Primary reader-facing edition | `Errington_Complete_Gardening_Handbook.pdf` — Present; 1011 pages |

PDF inventory and page-review snapshot: **11 documents, 2621 pages, 0 inspected**. This includes reader PDFs, legacy/source PDFs, and internal review artifacts; it is not print approval.

| PDF | Inventory role | Pages | SHA-256 |
|---|---|---:|---|
| `Errington BC Zone 8a Planting Calendar.pdf` | historical source document; not a current recommendation | 89 | `12c570c5f225fa9dcfeba3af7f9b01a655acf86961341a58e8b89778d9860ca7` |
| `Errington_Complete_Gardening_Handbook.pdf` | primary reader edition | 1011 | `fd464fc198ec3812dd0dba5f123576301791fed387dde39f85c07a5fbc48ee96` |
| `publications/components/Errington_Botanical_Illustration_Collection.pdf` | component | 277 | `d526e11521d68404f844e3d5c3189adda892d6701b85d686c52a49ae1390dfed` |
| `publications/components/Errington_Educational_Figure_Collection.pdf` | component | 60 | `c901e7ec18126252fe685756f51af5fbb0911e2494def6cb79ba293129678891` |
| `publications/components/Errington_Gardening_Encyclopedia.pdf` | component | 335 | `ee2ec581093d5be1fada230ecc097c80996c79c2cadbcc79bccf32152817814a` |
| `publications/components/Errington_Illustrated_Plant_Directory.pdf` | component | 293 | `c8bdb5181eee47391b85241829830fbe9f303529930996f74da8479bc47b3676` |
| `publications/components/Errington_Monthly_Gardening_Guide.pdf` | component | 44 | `e7b28eaa8cb5263db06da37908dcb3e1abdde5fc41c0fb0b62ca24b0e5c6a27c` |
| `publications/historical/Vegetable_Gardening_Encyclopedia_With_Sp.pdf` | legacy/alternate publication; current publication status unresolved | 261 | `35aa5f9e536f0751da9850dce0e276f5c5205252627fbfe9109ebaf36acc23d9` |
| `publications/review/Errington_Educational_Figure_Review.pdf` | internal review artifact | 60 | `6d0a539a4272394b3240f21f61f02b82e7636e4d5635911d8cb8ec7097e263b1` |
| `publications/review/Errington_Image_Review_Checklist.pdf` | internal review artifact | 174 | `0c708b210931f0e20d0cf4742e7c9eb37f18783e92492fe4c8d0a010fbbe20e0` |
| `reports/historical_review/CONTACT_SHEET.pdf` | internal review artifact | 17 | `0798f2f6a09156c9dda4c834831acb7250e29c54467acf61d82366a595dc747d` |

## Outstanding release gates

- Independently verify the taxonomy, horticultural claims, local timing, and climate evidence for all applicable plants.
- Review calendar transcription and grouped recommendations against the source; keep source transcription separate from advice.
- Verify every image's identity, morphology, creator, license, checksum, and hash-bound independent approval; keep unapproved assets out of publications.
- Complete source-backed educational figures, accessibility review, and page-by-page print and visual QA.
- Broken-reference checking is limited to PDF table-of-contents destinations; manuscript cross-references are not checked by this report.
- Tests are not run by this report. Verify hosted jobs for the exact current commit with `gardening audit-hosted-ci --require-ready`; missing runs, `action_required`, zero-job runs, stale commits, and failed jobs do not pass.
- Obtain qualified human botanical, horticultural, rights, and publication review.
