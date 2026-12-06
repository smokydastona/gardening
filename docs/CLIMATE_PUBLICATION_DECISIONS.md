# Climate and Regional Publication Decisions

Editorial decisions recorded 2026-11-29 on the project owner's instruction. They set how the encyclopedia words regional
climate. They are **owner editorial decisions, not independent botanical or climatological verification**, and they do
not mark any plant claim, calendar entry or illustration as verified or approved.

**Date provenance.** The decision was given in a project session on 2026-11-29 (UTC) and first committed in `f0a253a`
(2026-11-29 06:17 UTC). The PDFs carry no build date, so an editorial review that dates the handbook 2026-11-28 was
reading an earlier build or assumed the date; the decision is not future-dated relative to its commit. The original
instruction exists only in the session record, not as a signed document, so the date rests on the commit history.

## 1. Hardiness

- Use **Canadian Plant Hardiness Zone 8a (1991–2020)** as the conservative regional planning baseline.
- Label it the Canadian system, never USDA 8a.
- Standard label: **Canadian Plant Hardiness Zone 8a — provisional regional planning baseline; not independently
  human-verified for every Errington location.** It is an editorial choice, not a completed climatic verification.
- Do not describe Errington as 8b. Mention that sheltered, warmer sites may behave more like 8b and exposed, elevated or
  frost-prone sites worse; do not generalize either way.
- Support in the repository: the NRCan polygon layer returned 8a at the Errington gazetteer point
  (`research_evidence/relay/hardiness-zone-polygons/`, see `reports/ERRINGTON_HARDINESS_ZONE_RECONCILIATION.md`).
  The chart images' "8b" labels remain preserved as source statements and are not repeated as fact.

## 2. Climate figures

- Report station observations only with station name, elevation, observation period and distance from the site.
- Never merge different stations into an "Errington average", and do not present a station's frost dates as the frost dates
  of every garden in the area.
- Formal regional normals must come from the Environment and Climate Change Canada 1991–2020 normals (composite normals
  need at least 15 years of data in the period). Comox normals have been retrieved as distant station context;
  they do not establish normals for Errington. See `reports/CLIMATE_EVIDENCE_AUDIT.md`.
- Coombs and Qualicum Beach Airport are the nearby stations named by the owner. The third-party site used for their
  distances and record lengths is not an authoritative source; confirm against ECCC station metadata before publishing figures.
- April 15 and October 15 are **provisional calendar planning dates, not verified frost probabilities**, and are not
  authoritative frost boundaries.

## 3. Biogeoclimatic (BEC) terminology

- "13.1" is the **provincial BEC map edition** (owner-stated and now corroborated by the BC Data Catalogue lineage: "Version 13.1 (released 2026/07/08)"; see
  `reports/BEC_CLASSIFICATION_REVIEW.md`), not an ecological classification code.
- A classification is a unit code such as `CDFmm` or `CWHdm1`. Under BEC 13 some older names changed (for example `CWHxm1` is now `CWHdm1`).
- Assign a unit to a specific garden only by intersecting its location with the current provincial polygon layer. Do not
  assign a unit to a community by name. The earlier point query (`CDFmm` at the Errington gazetteer point) applies only to
  that point.

## Summary

| Subject | Decision |
|---|---|
| Regional hardiness | Canadian Zone 8a baseline, with microclimate qualification |
| Warmer or colder microclimates | Mention; never generalize |
| Climate figures | Named station observations, separate from ECCC normals |
| Frost dates | Planning estimates only |
| BEC map edition | 13.1 (catalogue-corroborated) |
| Errington BEC unit | By polygon intersection at a stated location, never assumed |

## Still open

Garden elevation and exact location, locally applicable climate normals, and
site-specific frost exposure.
