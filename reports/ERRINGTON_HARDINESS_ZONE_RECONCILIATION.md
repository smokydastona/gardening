# Errington Hardiness Zone Reconciliation (8a versus 8b)

Retrieved 2026-11-29. **Verdict: UNRESOLVED. Neither 8a nor 8b is confirmed or rejected.**
Canadian plant hardiness zones are **not** USDA zones; a USDA zone must not be substituted.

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

Until step 1 is done, the manuscript keeps both source statements attributed and does not assert a zone.
