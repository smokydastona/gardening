# Current release status

**Release decision: NOT READY FOR PUBLICATION.** This report reads current source, verification, asset, and PDF records. It does not treat populated fields or generated artwork as independent verification or approval.

Regenerate with `python generate_release_status.py`.

## Source and scope

- Source checksum and authoritative registry validation: **PASS**.
- Registry validator: `{'plant_records': 137, 'calendar_entries': 359, 'claim_records': 21}`.
- Historical plan: 125 category entries map to 123 distinct registry records; 2 repeated category entries are retained.
- 4 explicit plural-form name matches are used; these are common-name inventory matches, not taxonomic conclusions.
- 137 registry records are retained; 14 are additional to the distinct historical-plan names. See `reports/PLANT_SCOPE_RECONCILIATION.csv`.
- Calendar source entries retained: 359; grouped entries still marked for review: 158.
- Profiles not explicitly verified: 137; taxonomy records explicitly marked `requires-resolution`: 15.
- Plants without any claim-source row: 132; claim rows not marked verified: 21.

## Research and human verification

- Plant verification records: 137; profile states: `{'pending-verification': 137}`; taxonomy states: `{'pending-verification': 122, 'requires-resolution': 15}`; timing states: `{'pending-verification': 94, 'source-record-exists-not-reviewed': 43}`.
- Records explicitly marked verified in the plant register: 0 profiles, 0 taxonomies, and 0 local timings.
- Claim-source rows: 21; evidence states: `{'conflicting-evidence': 6, 'source-transcribed': 15}`. A source row is not a verified profile.
- Canadian Plant Hardiness Zone 8a is documented as the provisional regional planning baseline; ECCC 1991–2020 normals, property-level conditions, and safe frost-date recommendations remain unverified. See `docs/CLIMATE_PUBLICATION_DECISIONS.md`.
- Deterministic verification snapshot: **CURRENT**; decision **NOT_READY** for 137 plants and 359 calendar entries.
- Claim evidence extracts or source locations recorded: 19 of 21; current claim statuses: `{'CONFLICTING_EVIDENCE': 6, 'REQUIRES_HUMAN_REVIEW': 15}`.
- Verification audit blockers: 26; structural errors: 0. See `reports/VERIFICATION_AUDIT.json`.
- Calendar entry-level review register: 359 records; 0 verified, 0 corrected, 0 rejected, 359 unresolved, 0 approved for publication. Missing source evidence: 359; unverified plant identities: 359; release-ready: False.
- Current PDF visual QA inventory: 7 publications and 1399 pages; 0 pages inspected. Hash/page snapshot errors: 0; release-ready: False.

## Assets and publications

- Plant concept candidates: 137 manifest rows; 137 hashes match; 0 missing or mismatched files/hashes; 0 repeated file hashes.
- Plant artwork manifest: 137 expected asset files are marked missing; 137 registry entries lack an approved illustration.
- Plant illustration assets explicitly marked approved in the asset manifest: 0.
- Educational figures: 36 manifest rows; 36 hashes match; 0 missing or mismatched files/hashes; 0 repeated file hashes; 0 marked approved.
- Educational figures without recorded source references: 0.
- Export-format completeness beyond the PNG files declared by current manifests is not assessable; required per-asset export formats are not recorded.

PDF publication-set structural validation: **PASS** (The complete reader edition and 5 component PDFs passed structural and metadata checks.)

| PDF role | Current file check |
|---|---|
| Validated component / build input | `Errington_Gardening_Encyclopedia.pdf` — Present; 300 pages |
| Validated component / build input | `Errington_Monthly_Gardening_Guide.pdf` — Present; 44 pages |
| Validated component / build input | `Errington_Illustrated_Plant_Directory.pdf` — Present; 156 pages |
| Validated component / build input | `Errington_Botanical_Illustration_Collection.pdf` — Present; 140 pages |
| Validated component / build input | `Errington_Educational_Figure_Collection.pdf` — Present; 39 pages |
| Primary reader-facing edition | `Errington_Complete_Gardening_Handbook.pdf` — Present; 681 pages |

## Outstanding release gates

- Independently verify the taxonomy, horticultural claims, local timing, and climate evidence for all applicable plants.
- Review calendar transcription and grouped recommendations against the source; keep source transcription separate from advice.
- Verify every image's identity, morphology, creator, license, checksum, and hash-bound independent approval; keep unapproved assets out of publications.
- Complete source-backed educational figures, accessibility review, and page-by-page print and visual QA.
- Broken-reference checking is limited to PDF table-of-contents destinations; manuscript cross-references are not checked by this report.
- Tests are not run by this report. Hosted CI is not queried; verify test and CI results for the current revision separately.
- Obtain qualified human botanical, horticultural, rights, and publication review.
