# External open-data repositories (reviewed 2026-11-29)

Licences read from the GitHub API. **Rule:** no external data is treated as verified evidence.
Only permissively licensed data may be copied; unlicensed repositories ("no licence" = all rights
reserved) are leads only. AGPL/GPL application code is never copied into this repository.

| Repository | Licence | Use here |
|---|---|---|
| cwfrazier1/openplantdb | CC0-1.0 | Used: secondary cross-reference (`reports/OPENPLANTDB_CROSSREF.csv`, commit `3f1ec7f`). 41,537 unreviewed records; a lead for zones/sun/water/size, not evidence. Raw files (135 MB) are not committed. |
| openfarmcc/OpenFarm | MIT (archived; the hosted data went offline) | Candidate; the repository holds application code, not the dataset. |
| Michael-A-Kuykendall/botanica | Apache-2.0 | Candidate once data files are inspected; AI-assisted content must be treated as unreviewed. |
| plantnet/PlantNet-300K | BSD-2-Clause | Code is BSD; image licences are per-image (Pl@ntNet/CC) and must be checked before any use as AI reference input. |
| christabor/plantstuff | MIT | Scrapers of other sites; the upstream terms govern the data. |
| bripatch/plant-variety-database, Luminoid/plantfolio-common-plants, FloraaDB/houseplants-botanical-floradb, bmaitner/RBIEN, brycejohnston/awesome-agriculture, MartinWa/growbook | NOASSERTION | Licence unclear; read the licence file before any reuse. Houseplant sets are low relevance to a BC garden. |
| heydenberk/gardening-data, vrachieru/plant-database, yhz61010/PlantsDataCenter, cwyse/usdazone, Cybonic/HORTO-3DLM, Plantify, Gardening-Planner, thevegetalist | none | Not reusable; leads only. |
| treflehq/trefle-api, sparshsam/opensprout, wetlabs-dev/AxilDB | AGPL-3.0 | Software, not a data source; do not copy code. |
| hortusfox-web, plant-it, Florae, happy-plants, PlantPal, garden-planner, Prairie-Crocus (listed as Site-and-Pattern) | MIT/GPL/BSD apps | Plant-management applications; no data to ingest. |

The authoritative sources remain GBIF, POWO, WFO, ECCC and university extension publications.
Regenerate the cross-reference with `python -m gardening.research.openplantdb DATA_DIR COMMIT`.
