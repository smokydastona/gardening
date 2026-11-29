# Climate Evidence Method

1. Raw retrieval runs through `.github/workflows/research-relay.yml` (the sandbox only reaches the GitHub API);
   results are stored under `research_evidence/relay/<request_id>/`. A successful fetch is not verification.
2. `gardening audit-climate` computes the station inventory, frost statistics and annual summaries from the stored ECCC daily data
   (`reports/VANCOUVER_ISLAND_CLIMATE_STATIONS.csv`, `reports/ERRINGTON_FROST_STATISTICS.csv`,
   `reports/climate_audit/STATION_ANNUAL_SUMMARY.csv`). Percentiles are nearest-rank; years with insufficient coverage are excluded; nothing is interpolated.
3. Statistics are for stations, not Errington. Prefer currently operating stations and state when a station has ended.
4. Hardiness raster samples (`scripts/climate/sample_raster.py`) record raw values only; zones are decoded only when an official legend is cited.
5. Canadian hardiness zones, USDA zones and BEC units are distinct and must not be substituted for one another.
6. Observed and projected climate are reported separately; no projection is used in manuscript text until retrieved and cited.

Reports: `reports/CLIMATE_EVIDENCE_AUDIT.md`, `reports/ERRINGTON_HARDINESS_ZONE_RECONCILIATION.md`,
`reports/BEC_CLASSIFICATION_REVIEW.md`.

