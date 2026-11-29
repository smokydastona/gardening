# BEC Classification Review

Retrieved 2026-11-29 from the BC Geographic Warehouse WFS using
`cql_filter=INTERSECTS(GEOMETRY,SRID=4326;POINT(lon lat))`; raw output is in
`research_evidence/relay/bec-point-queries/`. A manual BC Albers (EPSG:3005) conversion agreed with the server filter.
Bounding-box queries were unusable (they return envelope-matched multipolygons).

| Location (BCGNIS gazetteer point) | BEC unit |
|---|---|
| Errington (49.2889, −124.3694) | CDFmm (Coastal Douglas-fir, moist maritime) |
| Parksville, Qualicum Beach, Nanaimo | CDFmm |
| Qualicum Beach Airport, Little Qualicum Hatchery | CDFmm |
| Port Alberni (49.2344, −124.8058) | CWHdm2 (Coastal Western Hemlock, dry maritime) |

## Version

* BEC Web: "Current version is Version 13, published May 2026". The catalogue record was modified 2026-07-09.
* The version history says v13 remapped the whole Coast Area, so older printed units may differ.
* **"Version 13.1 (July 2026)" is not verified.** The queried layer has no version attribute, so the result is
  "current as served on 2026-11-29".

## Interpretation and limits

* The result applies to gazetteer points, not to a specific garden. Boundaries near Errington could differ at property scale.
* BEC describes ecosystems and climate regimes; it is **not** a plant hardiness zone and is not used as one.
* CDFmm being the warmest, driest coastal unit is consistent with the observed dry summers at QBA Airport (§4 of the
  climate audit), but this is not used to derive frost dates.
* The subzone/variant/phase for Errington was not separately mapped (the layer returned subzone level; variant and phase fields were not evaluated).
