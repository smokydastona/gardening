# External open-data repositories (reviewed 2026-11-29)

Licences read from the GitHub API. **Rule:** no external data is treated as verified evidence.
Only permissively licensed data may be copied; unlicensed repositories ("no licence" = all rights
reserved) are leads only. AGPL/GPL application code is never copied into this repository.

| Repository | Licence | Use here |
|---|---|---|
| cwfrazier1/openplantdb | CC0-1.0 | Used: secondary cross-reference (`reports/OPENPLANTDB_CROSSREF.csv`, commit `3f1ec7f`). The pinned JSON contains 41,537 unreviewed records, despite the upstream README's stated 294. A lead for zones/sun/water/size, not evidence. Raw data is not committed. |
| openfarmcc/OpenFarm | MIT (archived; the hosted data went offline) | Candidate; the repository holds application code, not the dataset. |
| joergmlpts/nature-id | MIT (code) | Research lead: classification requires separately installed models and taxonomy data. Check model and image terms independently; predictions do not establish species identity or artwork accuracy. |
| Its-YashSoni/Medicinal-Plant-Identification | MIT (code) | Research lead; trained weights, datasets and licensing must be independently assessed. Classification is not medical advice or a basis for identification. |
| Angelsini/plant-disease-detection | MIT (code) | Research lead; dataset and model permissions and performance must be independently assessed. Disease classification is not a diagnosis. |
| Khushi256/plant-disease-detector | No GitHub licence identified | Research lead only; no code or model reuse without confirmed permission. |
| Michael-A-Kuykendall/botanica | Apache-2.0 | Candidate once data files are inspected; AI-assisted content must be treated as unreviewed. |
| plantnet/PlantNet-300K | BSD-2-Clause | Code is BSD; image licences are per-image (Pl@ntNet/CC) and must be checked before any use as AI reference input. |
| christabor/plantstuff | MIT | Scrapers of other sites; the upstream terms govern the data. |
| bripatch/plant-variety-database, Luminoid/plantfolio-common-plants, FloraaDB/houseplants-botanical-floradb, bmaitner/RBIEN, brycejohnston/awesome-agriculture, MartinWa/growbook | NOASSERTION | Licence unclear; read the licence file before any reuse. Houseplant sets are low relevance to a BC garden. |
| heydenberk/gardening-data, vrachieru/plant-database, yhz61010/PlantsDataCenter, cwyse/usdazone, Cybonic/HORTO-3DLM, Plantify, Gardening-Planner, thevegetalist | none | Not reusable; leads only. |
| treflehq/trefle-api, sparshsam/opensprout, wetlabs-dev/AxilDB | AGPL-3.0 | Software, not a data source; do not copy code. |
| hortusfox-web, plant-it, Florae, happy-plants, PlantPal, garden-planner, Prairie-Crocus (listed as Site-and-Pattern) | MIT/GPL/BSD apps | Plant-management applications; no data to ingest. |

PlantSolve's [developer documentation](https://www.plantsolve.com/developers/) describes a
beta API under CC BY 4.0 with required attribution and canonical links. Its
[dataset description](https://www.plantsolve.com/dataset/) focuses on houseplants and
aquarium plants, so it is a secondary lead rather than an authority for outdoor Errington
growing advice. No PlantSolve data is incorporated into this report. If used later, preserve
the resource's citation and applicable licence terms and independently verify each claim.

The authoritative sources remain GBIF, POWO, WFO, ECCC and university extension publications.
OpenPlantDB matching is a name-string lookup, not taxonomic reconciliation: synonym, hybrid,
subspecies and cultivar equivalence are not established. It never uses USDA zones as Canadian
zones. If multiple records match a species, the report records the count but withholds all
individual cultivar and care fields rather than choosing an arbitrary match. Genus-only matches
are not species matches. Even a single candidate is unverified and is not planting advice.

To reproduce the checked-in report, obtain `data/plants.json` from upstream commit
`3f1ec7fb8c0e6c0c2527789093670161c9f56eb9` and verify the blob SHA against the
[GitHub contents API for that commit](https://api.github.com/repos/cwfrazier1/openplantdb/contents/data/plants.json?ref=3f1ec7fb8c0e6c0c2527789093670161c9f56eb9).
Place it in `DATA_DIR/plants.json`, then run:

```sh
python -m gardening.research.openplantdb DATA_DIR 3f1ec7fb8c0e6c0c2527789093670161c9f56eb9 \
  --expected-blob-sha 7b1ecdd5c922bfd0ddd0d12c103899c4abcd52b9
```

The command rejects a blob mismatch and includes the dataset SHA-256
`c655245482533ce31636b13ff87ff3b43a8c8a453244cfd068dd39e6fcf0eb4b` in every output row.
The commit-to-blob relationship must be verified independently as above: the supplied commit
and expected blob are caller assertions, not a network attestation by the script.
