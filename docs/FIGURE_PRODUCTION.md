# Educational figure production and review

The repository retains 57 stable educational figure IDs. The original 36 specifications
remain in `educational_figures/diagrams/specs/production_specs.json`; 21 additional
review candidates are kept separately in `educational_figures/diagrams/specs/extended_specs.json`.
Specifications define the intended chapter, explanatory purpose, labels, caveats, diagram
type and source records. The records are candidates, not verified claims.

## Render candidates

```sh
.venv/bin/gardening figures render
.venv/bin/gardening figures validate
.venv/bin/python produce_publication_assets.py
.venv/bin/python build_publications.py
```

The renderer creates 2400 × 1600 PNGs with 300-DPI metadata and a JSON sidecar containing
the exact image and specification hashes, source records, intended chapter and style
configuration. The asset build writes matching images and hashes to
`educational_figures/figure_manifest.csv`. The 21 added candidates are also placed beside
related chapters in the Core and Grower's Handbook sections, with a visible candidate status,
caption, and description. Rendering is deterministic and never changes an approval state.

## Source and scientific review

The current source URLs were discovered through search results. Direct page fetches failed
in the local production environment, so all source records are explicitly marked
`search_result_only_fetch_blocked`; they are not complete evidence. Reviewers must open the
source, confirm that it supports the stated claim and diagram, resolve limitations, and
record a verbatim excerpt, exact page or section, reviewer and ISO review date before
considering a candidate technically ready. These source records are separate from an
independent scientific and editorial approval of the image and its metadata.

The GitHub-hosted Research Relay workflow can retrieve source pages when local access is
unavailable. The owner confirmed workflow-based access on 2026-11-30. Its `fetch-urls` job
publishes raw responses to the repository; check redistribution rights before using it for
any source. Retrieval alone does not establish that a page supports a claim or constitute
review. See the preliminary [publisher rights screening](../reports/FIGURE_SOURCE_REDISTRIBUTION.md).

Review the separate `../publications/review/Errington_Educational_Figure_Review.pdf`, which contains all rendered
candidates, captions, stable IDs and source states. The review packet remains distinct from
the reader edition; chapter-placed diagrams in the working handbook are explicitly labeled
as candidates, not approved teaching art. Check spelling, labels, quantities, units, relationships,
legibility at print size and the figure's fit to its intended chapter. Any approval must be
made by a real reviewer and bound to the exact image hash; this renderer cannot provide that
approval. The reader-facing collection does not yet support publishing approved figures;
setting a manifest status to `approved` cannot satisfy the edition gate. A future
publication path must bind approval to the exact image and metadata, preserve the review
across rebuilds, and verify it before embedding.

Several concepts were qualified to avoid overstating general rules:

- The hardening-off visual no longer implies a universal seven-day schedule; the cited
  search result describes a two-week approach, and timing still depends on conditions.
- Crop rotation is presented as a flexible record-and-plan cycle, not a universal four-year
  sequence.
- The spacing example distinguishes intervals from endpoint-inclusive planting positions.
- Flower anatomy, monocot/eudicot traits, pollination, root forms, harvest cues and pollinator
  habitat are explicitly generalized or qualified where species and local conditions vary.
- Soil texture classes are not placed on approximate triangle boundaries; the figure
  points reviewers to the official NRCS class boundaries instead.

These are editorial safeguards, not substitutes for direct source review. No educational
figure is currently approved or eligible for publication.
