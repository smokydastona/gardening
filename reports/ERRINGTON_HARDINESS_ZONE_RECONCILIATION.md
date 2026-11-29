# Errington Hardiness Zone Reconciliation (8a versus 8b)

Retrieved 2026-11-29.

**Verdict (updated): Errington is in Canadian Plant Hardiness Zone 8a on the official 1991–2020 map.**
This is a mapped regional classification, not a guarantee of conditions at an individual garden.
The charts' "8b" is **contradicted** by the official map at the Errington gazetteer point; the PDF's "8a" is **consistent**.
Canadian plant hardiness zones are **not** USDA zones; this is not a USDA Zone 8a result.
Status: evidence retrieved and cross-checked by this audit; **not human-approved**, and no manuscript
text or source file was changed.

## Official point-in-polygon result (primary evidence)

Dataset: "Plant Hardiness Zones of Canada", Open Government record `adda404d-93e4-48e9-b6bf-5d1d3952ff22`
(metadata modified 2026-04-07; Atlas of Canada 4th edition page modified 2026-08-11), published by Natural Resources Canada.
Layer: `https://maps-cartes.services.geo.ca/server_serveur/rest/services/NRCan/PlantHardiness_en/MapServer/0`
(ESRI REST polygon layer, field `zone`). Its description states it is built from a formula using seven
climate variables and 1991–2020 averages; the single-variable extreme-minimum (USDA-style) map is described as a separate product.
Query: `geometry=<lon>,<lat>&geometryType=esriGeometryPoint&inSR=4326&spatialRel=esriSpatialRelIntersects&outFields=*&returnGeometry=false&f=json`
(run 46227987611, `research_evidence/relay/hardiness-zone-polygons/`; response SHA-256 prefixes: Errington `ad9d36fe071a3ca7`, Nanaimo `ad27803276ceaaf1`).

| Point (BCGNIS gazetteer) | Official zone | Raster index 1991–2020 | Consistent with 80–84 = 8a, 85–89 = 8b, 90–94 = 9a? |
|---|---|---|---|
| Errington (49.2889, −124.3694) | **8a** | 83 | yes |
| Errington, 2 km buffer | only 8a returned | n/a | n/a |
| Qualicum Beach | 8a | 83 | yes |
| Parksville | 8a | 84 | yes |
| Port Alberni | 8a | 81 | yes |
| Nanaimo | 9a | 90 | yes |

The index bands (80–84 = 8a etc.) were supplied by the project owner from the NRCan methodology page, which this audit could
not retrieve. They are **not independently sourced**, but all five official polygon results agree with them, which supports (does not prove)
that the sampled raster is the Canadian suitability index. The 2025 paper independently describes five-unit subzone intervals.
Coordinate uncertainty: the point is a BCGNIS population-centre location; the map cell is about 1.8 km wide, so a garden near a
boundary could differ. Zone 9a on this map lies only around Nanaimo and farther south here, consistent with the paper's statement
that 9a is limited to the southern Island and Vancouver area.

## Remaining checks

* Cross-check against the official downloadable map (`.../StaticMaps/phz_600dpi.pdf`, 36 MB; not fetched).
* Retrieve the NRCan classification table directly (planthardiness.gc.ca failed SSL verification; a technical limitation, not an evidence gap, now that equivalent official data were obtained).
* Human review of the result and the garden's elevation.

# Earlier findings (preserved)

## Claims in the sources

* Calendar PDF and its transcription: "Zone 8a" throughout.
* Both summary chart images: "Zone 8b".
* Neither identifies an author, a data year or a hardiness system. The two statements remain preserved.

## Evidence gathered

NRCan open-data rasters `plant_hardiness/phz1961-1990_canada.tif`, `phz1981-2010_canada.tif` and
`phz1991-2020_canada.tif` were sampled remotely (run 46226932406,
`research_evidence/relay/hardiness-raster-sample/`). Each is a single-band float32 raster in EPSG:4269 at 1/60°
(about 1.8 km by 1.2 km at this latitude). The files have **no colour table, band description or zone legend**.

Raw values at the gazetteer point (49.2889, −124.3694) and nearby points:

| Point | 1961–1990 | 1981–2010 | 1991–2020 |
|---|---|---|---|
| Errington | 78 | 76 | 83 |
| Qualicum Beach | 77 | 76 | 83 |
| Parksville | 78 | no data | 84 |
| Nanaimo | 81 | 80 | 90 |
| Port Alberni | 80 | 74 | 81 |
| QBA Airport station | 77 | 77 | 84 |

The values are a continuous index. The mapping from index to zone letters (for example 8a/8b) is not in the
files and was **not guessed**. The pixel spacing (about 1.8 km) means a single pixel does not describe a garden.
The 1961–1990 and 1991–2020 files also differ in grid origin and nodata convention from 1981–2010, and one point returned nodata, so
comparing across editions needs care.

## What is still needed

1. The official legend or classification table from planthardiness.gc.ca or the NRCan data record
   (the site failed SSL verification from the runner), or the McKenney et al. (2025) Table that gives index-to-zone thresholds.
2. Confirmation that the raster is the "2025 update" referred to in the assignment.
3. A human lookup of the Errington location on the official viewer, recorded with date and screenshot.

## Related facts

* BEC subzone CDFmm is a vegetation classification and says nothing about hardiness.
* The coldest annual minima observed at QBA Airport (−13.2 °C in 2008) are station data, not zone values.
* The Scientific Reports paper (doi:10.1038/s41598-025-00931-5, 2 July 2025) describes both a Canadian and a
  USDA-style system; the Canadian figure applies here.

The manuscript and source transcriptions are unchanged and keep both source statements attributed.
