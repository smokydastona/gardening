# Errington Gardening Encyclopedia

[Download the Complete Gardening Handbook](Errington_Complete_Gardening_Handbook.pdf)

**Working reader edition · not approved for publication.** The handbook is
the primary all-in-one reference for gardeners in Errington and Central Vancouver Island,
British Columbia. It brings together the encyclopedia, monthly gardening guide, illustrated
plant directory, botanical illustration collection, and educational figure collection.

## Project status

This is a source-led, actively maintained gardening reference—not an approved gardening
authority. The project preserves the supplied calendar, its 359 transcribed entries, 137
stable-ID plant records, source-page references, evidence, and review history. A reproducible
build and structural PDF checks establish software and document integrity only; they do not
establish scientific accuracy or publication approval.

The [authoritative project dashboard](docs/project/PROJECT_STATUS.md) and
[current release status](reports/CURRENT_RELEASE_STATUS.md) report generated counts and
current blockers, including the handbook's current page count. Current records include:

- **Plants:** 137 records; independent taxonomy and plant-profile verification remains
  incomplete.
- **Calendar:** 359 entries; 359 remain unresolved for review and recommendation approval.
  Transcription is not horticultural verification.
- **Climate:** Canadian Zone 8a and the April 15 and October 15 frost anchors remain
  provisional planning dates, not independently verified local growing guidance.
- **Botanical illustrations:** no images are approved. Candidate and historical artwork
  remain subject to identity, provenance, rights, and human review.
- **Educational figures:** 57 registry records; none are approved. The 36-figure count in
  the dated implementation register is a historical snapshot, superseded by the current
  figure manifest.
- **Publication pages:** renders and AI-only anomaly screening are tracked separately from
  human inspection. The dashboard reports the current page-level counts; no inspection or
  approval is inferred from rendering or AI screening.

## Build and test

Python 3.12 is supported. From the repository root:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock.txt
.venv/bin/python build_all.py
.venv/bin/python generate_release_status.py
.venv/bin/python -m pytest
```

The build validates protected sources, regenerates five component PDFs and the complete
handbook, and updates machine-readable QA and release reports. See
[build and release](docs/BUILD_AND_RELEASE.md) for visual review and publication gates.

## Research, records, and reports

- **Source material:** supplied calendar and chart assets at the repository root; protected
  checksums are listed in [`SOURCE_SHA256SUMS.txt`](SOURCE_SHA256SUMS.txt). Structured plant,
  calendar, claim, and verification records are kept in the root CSV/JSON registers and
  `claims/`, `botanical_evidence/`, and `research_evidence/`.
- **Methods:** [source policy](docs/SOURCE_POLICY.md),
  [botanical verification](docs/BOTANICAL_VERIFICATION.md),
  [calendar methodology](docs/CALENDAR_METHODOLOGY.md), and
  [climate evidence](docs/CLIMATE_EVIDENCE.md).
- **Reports:** machine-readable [repository inventory](reports/REPOSITORY_INVENTORY.json),
  [publication register](publications/manifests/PUBLICATION_REGISTER.json),
  [page visual QA](reports/PAGE_VISUAL_QA.json), and
  [historical image review](reports/ILLUSTRATION_BRANCH_REVIEW.csv) with its
  [archival manifest](reports/historical_review/ARCHIVE_MANIFEST.json).
- **Documentation:** start at the [documentation index](docs/README.md); the
  [repository structure](docs/REPOSITORY_STRUCTURE.md) describes the current paths and
  migration state.

## Contributing

See [contribution guidance](CONTRIBUTING.md). Preserve source provenance and existing
verification decisions. Do not mark a plant, calendar recommendation, illustration, figure,
or publication page verified or approved without the required independent evidence and
human review. Update the relevant tests and generated reports when changing source records.
