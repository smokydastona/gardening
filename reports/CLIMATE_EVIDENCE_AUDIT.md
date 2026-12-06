# Climate Evidence Audit — Errington and Central Vancouver Island

Original retrieval date: 2026-11-29; updated 2026-12-06. Raw earlier evidence:
`research_evidence/relay/` (climate-*, bec-*, hardiness-*).
Computation: `gardening audit-climate` (`src/gardening/validation/climate_audit.py`).

**Status: PARTIAL (hardiness zone now resolved to 8a on the official map). All figures are station-level, not Errington-specific. Nothing here is approved
encyclopedia content, and no manuscript text has been changed.**

## 1. Sources actually retrieved versus assigned

| Assigned source | Retrieved? | Notes |
|---|---|---|
| NRCan 1991–2020 hardiness zones (2025 update) | Yes, via official alternatives | `planthardiness.gc.ca` failed SSL verification (technical limitation). Open Government dataset `adda404d-…` polygon layer queried point-in-polygon: Errington = 8a. Rasters sampled (index 83). The "2025 update" label is not confirmed; the Atlas page says 4th edition, 1991–2020, modified 2026-08-11. |
| BEC Map "v13.1 (July 2026)" | Catalogue confirms 13.1; layer queried | The queried layer carries no version attribute, so its edition is not established. See `reports/BEC_CLASSIFICATION_REVIEW.md`. |
| ECCC 1991–2020 normals | Comox retrieved; local applicability unresolved | The earlier API collection held 1981–2010; the Comox 1991–2020 web table is now accessible. See §10. |
| PCIC (Plan2Adapt, Climate Explorer) | **Not retrieved** | JS applications; the services endpoint returned 503. Assessed from documentation only (§6). |
| ClimateBC v7.70 (April 2026) | Version confirmed on `climatebc.ca/Versions`; **model not run** | Windows/web tool; no Errington output was generated. |
| Scientific Reports 2025 (McKenney et al.) | HTML retrieved, doi:10.1038/s41598-025-00931-5, 2 July 2025 | Tables were not in the retrieved HTML; no zone for Errington was read from it. |

## 2. Stations (most current preferred)

Full list of 67 stations: `reports/VANCOUVER_ISLAND_CLIMATE_STATIONS.csv` (identifiers, coordinates,
elevation, daily-record dates, current/ended flag, distance to the Errington gazetteer point).
"Current" means the last daily record is within 365 days of the retrieval date.

* **Qualicum Beach Airport (1026562)** is the nearest current station (5.7 km, 58.2 m). Temperature
  record begins 2006-11. This is the primary local reference.
* Little Qualicum Hatchery ended 2025-07-22; Coombs ended 2010. Parksville and Qualicum Beach town
  have no current stations. They are shown for context only.
* Nanaimo A is split across 1025365 (current, only 7–8 usable years), 1025369 (interim) and 1025370 (to 2016).
* Port Alberni (AUT) 1036B06 is current.

Errington's own elevation and microclimate are unknown; no garden-specific data were supplied.

## 3. Frost statistics (observed, station-level)

Method: daily minimum ≤ 0 °C; spring window Jan–Jul, autumn Aug–Dec; ≥90% daily coverage per year;
nearest-rank percentiles; no interpolation or imputation. Thresholds 0, −2 and −4 °C and both
`all_available` and `2011_onward` windows are in `reports/ERRINGTON_FROST_STATISTICS.csv`.
Percentiles are date-of-year of the empirical distribution, not forecasts.

| Station | Last spring frost p10/p50/p90 | First autumn frost p10/p50/p90 | Median frost-free days | Years (spr/aut) |
|---|---|---|---|---|
| Qualicum Beach Airport (current) | Mar 22 / Apr 14 / Apr 28 | Oct 11 / Oct 27 / Nov 11 | 196 | 20 / 19 |
| Little Qualicum Hatchery (ended) | Apr 14 / Apr 23 / May 16 | Sep 22 / Oct 10 / Oct 22 | 165 | 18 / 19 |
| Port Alberni (AUT) | Apr 13 / Apr 28 / May 11 | Oct 03 / Oct 23 / Nov 09 | 180 | 29 / 27 |
| Alberni Robertson Creek | Apr 03 / Apr 23 / May 13 | Oct 07 / Oct 29 / Nov 15 | 191 | 28 / 28 |
| Nanaimo A, earlier (to 2016) | Apr 01 / Apr 14 / May 07 | Oct 15 / Oct 29 / Nov 10 | 197 | 24 / 23 |

Nanaimo A 1025365 (current) has too few years (8 / 7) for percentiles to be stable.

Empirical share of eligible years with at least one ≤ 0 °C day on or after 15 Apr: QBA Airport
0.50 (20 years), Little Qualicum Hatchery 0.889 (18 years), Port Alberni 0.83. On or after 1 May:
QBA 0.10, Hatchery 0.44. The corresponding share with a frost on or before 15 Oct was 0.211
at QBA Airport and 0.632 at the Hatchery (19 eligible autumns each). These are observed
station-level frequencies, not forecasts or site-specific probabilities. The spread between
stations shows that a single "Errington frost date" cannot be asserted.

## 4. Precipitation, temperature extremes, degree-days

Computed per station in `reports/climate_audit/STATION_ANNUAL_SUMMARY.csv` (years with ≥97% coverage
for totals/GDD, ≥95% for extremes).

* QBA Airport: mean annual precipitation 736 mm (12 complete years; range 499–1018 mm); June–August mean 65 mm (17 years);
  mean annual temperature 10.0 °C; mean GDD (base 5 °C) 2052; coldest annual minimum −13.2 °C (2008), −11.2 °C (2013).
* Little Qualicum Hatchery: about 1089 mm per year. Port Alberni (AUT): about 1800 mm per year and an absolute minimum of −17.4 °C.
* Nanaimo A (earlier record): absolute minimum −20 °C (2008).
* Precipitation is strongly seasonal (dry summers, wet winters) at every station; the summer-drought
  conclusion is observed, but its magnitude varies by site.

## 5. Assumption register (source-calendar claims)

| Prior assumption | Verdict | Evidence and limits |
|---|---|---|
| Errington is Zone 8a | **Supported (mapped, not human-approved)** | Official NRCan 1991–2020 polygon layer returns 8a at the gazetteer point; raster index 83 agrees. See reconciliation report. |
| Charts say Zone 8b | **Contradicted at the gazetteer point** | The source images are preserved unchanged. |
| Last frost about 15 Apr | **Supported as a median at QBA Airport only** | Half of eligible years had frost on or after that date; Hatchery median is 23 Apr and Port Alberni 28 Apr. Not a safe-planting date. |
| First frost about 15 Oct | **Mixed** | Median 27 Oct at QBA Airport, 10 Oct at the Hatchery. |
| About 183 frost-free days | **Unresolved, location-dependent** | Station medians 165–197. |
| About 1,200 mm annual rainfall | **Contradicted at QBA Airport (736 mm); supported only at wetter sites** | Errington's own value unknown. |
| Winter lows rarely below −12 °C | **Contradicted at QBA Airport** | −13.2 °C in 2008; −17.4 °C at Port Alberni. |
| Errington is in BEC CDFmm | **Supported at the gazetteer point** | See BEC review. |

## 6. ClimateBC and PCIC — usefulness and limits (unverified where noted)

* ClimateBC v7.70 downscales PRISM-based gridded data with monthly history through 2025 and can
  produce point values from latitude, longitude and elevation. It is a modelled surface; its error at
  a specific garden depends on elevation input and local cold-air pooling or marine influence.
  **No output was generated here**, so any numeric claim from it would be unsupported.
* PCIC Plan2Adapt and Climate Explorer give regional and gridded projections and station-based
  products. They could not be queried; their regional summaries do not provide a garden-scale value.
* Neither tool replaces a measured local record. Use them to check against QBA Airport once run manually.

## 7. Observed versus projected

Everything in §3–§5 is **observed historical** record. No projections were retrieved. The
CanDCSU6 and PCIC projection collections exist but were not queried; therefore, **no climate-change
statement about planting calendars, irrigation, perennial survival or plant selection is promoted**.
The retrieved McKenney et al. abstract reports that Canadian hardiness zone values rose by about
half a zone to two zones between 1961–1990 and 1991–2020 and that zone 9a is limited to the Victoria and
Vancouver areas; this is a national-scale statement, not an Errington value. The raw raster index
at Errington rises from 78 (1961–1990) to 76 (1981–2010) to 83 (1991–2020), but the index has no
decoded legend and the three rasters differ in grid and nodata handling, so the change is not interpreted.

## 8. Limitations

Short station records (QBA temperature from 2006), distance and elevation differences, gazetteer
points rather than garden plots, no locally established 1991–2020 normals, an unreachable NRCan
page, an unconfirmed version for the queried BEC layer and the lack of any ClimateBC or PCIC output.

## 9. Earlier ECCC 1991–2020 normals retrieval status (2026-11-29)

Retrieval was attempted and did **not** produce usable 1991–2020 normals; nothing was substituted.

- The ECCC OGC API `climate-normals` collection holds only 1981–2010 normals (`PERIOD_BEGIN` 1981, `PERIOD_END` 2010):
  Coombs (1021850) and Nanaimo A (1025370) have records; Qualicum Beach Airport (1026562) and 1024638 return none
  (`research_evidence/relay/climate-normals-errington/`). These are a superseded period and must not be presented as 1991–2020.
- The API collection list (`research_evidence/relay/pilot-regional-1/001`) has no 1991–2020 normals collection.
- The 1991–2020 HTML result pages (`climate-sources-2/`, `pilot-regional-1/002`) return a page shell with no station data table.
- In the retrieved 1991–2020 station inventory (`climate-sources-3/`, 118 BC rows; completeness not established) the nearest
  station to the Errington gazetteer point is Comox A (1021830), about 61 km away; Coombs, Qualicum Beach and Nanaimo A do not appear.
  Comox A is too far to stand in for Errington.

Next options: the ECCC bulk-download service or the published 1991–2020 normals data files; otherwise publish only named
station observations as decided in `docs/CLIMATE_PUBLICATION_DECISIONS.md`.

## 10. Comox ECCC normals retrieved (2026-12-06)

The [ECCC 1991–2020 Comox composite station page](https://climate.weather.gc.ca/climate_normals/results_1991_2020_e.html?lstProvince=BC&searchType=stnProv&climate_id=1021830&dispBack=0)
returned a populated data table. Its daily mean temperature and precipitation threads both
use COMOX A (climate ID 1021830) from 1991-01-01 through 2020-12-31. The source lists
49°43′ N, 124°54′ W and elevation 25.6 m. The existing station inventory places Comox
approximately 61 km from the Errington gazetteer point.

The page reports annual daily mean temperature **10.2 °C** and annual precipitation
**1,152.2 mm**, each marked code A. These are Comox station normals, not Errington
measurements, garden-specific values, or frost probabilities. They should not be substituted
for local normals or treated as directly comparable to QBA Airport summaries from different
periods. The page notes that further quality assurance may change values.

The retrieved HTML response had SHA-256
`431a1a7b14996ff747d1360e1ac062940c37702ac363f8043f35c289b77ad1d2`.
The full response is not archived in the repository: its page-level
[terms](https://www.canada.ca/en/transparency/terms.html) restrict commercial redistribution
and include official symbols. The hash identifies the response inspected, not an archived
or independently reviewed source. Human review and local applicability remain open.
