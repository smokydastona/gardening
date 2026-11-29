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
* **Version 13.1 is now confirmed by the BC Data Catalogue.** Relay `pilot-camas-bec` item 005
  (`package_show?id=bec-map`, sha256 prefix 44a02345545f, retrieved 2026-11-29) lists "Version 13.1 (released 2026/07/08)" in
  its lineage statement and describes the map as "version 13.1, July 8 2026. Use this version when performing GIS analysis".
  The BEC Web page still says Version 13 (May 2026); the catalogue is the newer source.
* The queried WFS layer has no version attribute, so the point result (`bec-point-queries`, feature
  `BEC_BIOGEOCLIMATIC_POLY.5179290`, `MAP_LABEL` CDFmm) is "as served on 2026-11-29"; it is presumed, not proven, to be 13.1.
* The BEC Web MapDownloads URL returned 404.

## Interpretation and limits

* The result applies to gazetteer points, not to a specific garden. Boundaries near Errington could differ at property scale.
* BEC describes ecosystems and climate regimes; it is **not** a plant hardiness zone and is not used as one.
* CDFmm being the warmest, driest coastal unit is consistent with the observed dry summers at QBA Airport (§4 of the
  climate audit), but this is not used to derive frost dates.
* The subzone/variant/phase for Errington was not separately mapped (the layer returned subzone level; variant and phase fields were not evaluated).

## Statements kept separate

| Statement | Status |
|---|---|
| BEC map edition is 13.1 (released 2026-07-08) | Corroborated by catalogue lineage |
| CDFmm at the queried gazetteer point | Recorded result |
| Queried layer is Version 13.1 | Presumed, not proven (no layer-version attribute) |
| CDFmm for an individual garden or all of Errington | Not established |
