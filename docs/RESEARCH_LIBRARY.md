# Research and verification library

This is a register of **candidate** research sources, not evidence that any plant, claim,
image, or publication has been verified. Use the exact record or page supporting a claim,
not merely a source's homepage. See [source policy](SOURCE_POLICY.md),
[botanical verification](BOTANICAL_VERIFICATION.md), and
[climate methodology](LOCAL_CLIMATE_METHODOLOGY.md).

## Availability audit

On 2026-11-22, a redirect-following HTTP GET was attempted for each of the 52 URLs in the
original source audit. JSON Schema and GitHub Actions returned HTTP 200 without redirects.
The other 50 failed DNS resolution in the checking environment; this is **not** evidence
that those sites or paths are broken, and their redirects remain unknown. A browser attempt
on GBIF was blocked by the client. Search indexing provided supporting evidence for some
pages, but is not a live check. Additional URLs in this expanded library have not all been
individually checked. Recheck availability and redirects from a working network before
replacing a link or recording an access date for a claim.

The agent workflow service had no registered workflows and its documentation was unavailable
because extensions were not configured. The manually dispatched Build Encyclopedia GitHub
Actions workflow also runs `check_research_links.py` on a GitHub-hosted runner, checking
the URLs in this library and the previously blocked guide, climate, and GBIF links. It
also records limited metadata from the four priority sources, without uploading their full
contents. Download the `research-link-check` artifact for the access time, status,
redirects, metadata, and errors; a failed check makes the job fail, but available reports
are still uploaded. Run it from Actions or
with `gh workflow run build-encyclopedia.yml --ref <branch>` once the change is available
on that branch. The runner is an alternative network, not a guaranteed DNS bypass: DNS,
HTTP, access-control, and runner failures still need investigation. A reachable URL does
not verify its content, support a claim, or grant reuse rights. Review the original source
and record claim-level evidence separately. On 2026-11-23 at 18:02 UTC the hosted check
reached 67 of 89 candidate URLs, including all four priority URLs. Sixteen returned HTTP
errors and six had network errors; these results do not prove a site is permanently broken.
The [run and its artifact](https://github.com/smokydastona/gardening/actions/runs/45234001102)
contain individual results, subject to GitHub's artifact retention. Notable failures
included Kew HTTP 403, World Flora Online HTTP 503, a hostname mismatch on the supplied
`www.climat.meteo.gc.ca` URL, and certificate-chain failures on `planthardiness.gc.ca`.
The source metadata check found a 24-page pollinator PDF with no title or author in its PDF
metadata, an ECCC 1981-2010 station-data page, and the Open Government Plant Hardiness
Zones of Canada page. GBIF's match API returned `matchType: NONE` for "Arugula", not a
taxonomic identification. These checks do not replace reading sources or resolving
plant, climate, or rights questions. The Environment Canada
[historical data search](https://climate.weather.gc.ca/historical_data/search_historic_data_e.html)
was indexed as a possible alternative to the `www.climat` URL below, but its live availability
and any redirect from the original are unconfirmed.

The standalone link checker caches successful HTTP checks for seven days under
`build/research/link-cache/`; each cached result retains its original check timestamp and is
labelled `fresh`. Pass `--refresh` to bypass the cache, or `--cache-ttl-days 0` to disable
reuse. Failed, stale, and inaccessible URLs never become successful cache entries. Requests
are serialized per host, transient failures receive bounded retries, and an HTTP 429 or
`Retry-After` defers later uncached URLs on that host until the recorded retry time, including
across runs that restore the cache. The job still fails for blocked, deferred, or failed URLs
and uploads its report; its Actions cache preserves successful results even when a check fails.
Caching availability does not verify content or claims, and it does not bypass host access
restrictions.

The opt-in command `gardening research taxonomy --provider gbif` queries the GBIF Species
Match API for recorded plant names, with a one-second interval between registry requests
and a 90-day cache under `build/research/gbif-cache/`. It writes a JSON candidate report
and never modifies the registry or selects an accepted name. API matches, confidence scores,
and alternatives remain `REQUIRES_HUMAN_REVIEW`. During the 2026-11-23 implementation
session, direct DNS lookup for `api.gbif.org` failed in this environment, so no new
137-record GBIF report was fetched or included. Review the current GBIF API terms,
attribution requirements, match output, and alternatives before using any candidate as
taxonomic evidence.

### Exact GBIF record assessment

`python tools/research/assess_gbif_taxon.py TAXON_KEY "Expected scientific name"`
fetches the exact GBIF backbone record and checks its response integrity, dataset, name,
rank, status, authorship, and family. Redirected, incomplete, synonymous, or non-backbone
records do not pass. Its JSON output contains the original response text, its SHA-256,
retrieval time, exact URL, interpreted fields, and reasons for rejection. Retain the output
when using the record; a cached response retains its original retrieval timestamp.

A passing record supports only what GBIF says about that exact taxon. It does not establish
independence from other authorities, resolve synonyms or cultivar scope, support morphology,
establish image identity or rights, classify a dossier, or authorize publication or
illustration by itself. `gardening research assess` evaluates schema-v1 dossier snapshots,
claim-specific quotations, authority scopes, source independence, conflicts, applicable
morphology, and photograph metadata. It emits Tier 1/2/3, completeness, confidence, and
targeted review results; the shared illustration gate and prompt builder consume the
assessment. Tier 2 cannot draw unsupported traits, and final artwork still requires
hash-bound botanical, art-direction, and publication-rights reviews. The assessor's
deterministic source/citation checks do not replace expert interpretation of ambiguous prose.
For automated dossiers, every supported claim also requires a documented independent
source pair with distinct publisher, publication, source group, hash and non-overlapping
recorded lineage. See [botanical verification](BOTANICAL_VERIFICATION.md) for the required
metadata and limitations; distinct domains or two copies of one study are not independence.

The [all-plant hosted discovery run](https://github.com/smokydastona/gardening/actions/runs/47567632984)
failed with 37 provider errors: one OpenAlex rate limit, 33 subsequent OpenAlex open-circuit
results, and three ITIS response-schema errors. Its downloadable artifact contains candidate
records, not inspected or accepted evidence. The run's 137 completed checkpoint entries do
not mean every provider succeeded.

The retained OpenAlex response specified `Retry-After: 10206` (2 hours 50 minutes
6 seconds). The research client preserves the full provider cooldown rather than capping
it at five minutes. When a transient response requests more than five minutes, the current
request returns its explicit failure without sleeping; further requests to that host are
deferred until the cooldown expires. Shorter transient failures use bounded retries and
backoff with jitter. Cooldown deadlines are persisted in
`build/research/http-cache/host-cooldowns.sqlite3` using UTC epoch time, so restarting the
process does not reset a provider's wait. HTTP and browser capture share these deadlines.
The ITIS errors were HTTP 200 responses that could not be parsed as JSON; they are not
accepted as evidence or replaced with invented results. Local DNS still failed for
`api.gbif.org` on 2026-12-05; this does not establish ISP filtering or a provider outage.
Use the configured, administrator-approved network and resolver for diagnostics; do not
change shared DNS settings or evade provider restrictions with rotating proxies.

## Botanical identity and scientific verification

Prioritize accepted names, synonyms, taxonomic concepts, and descriptions. Kew and World
Flora Online can disagree; document differences rather than silently selecting a name.

| Resource | URL | Use |
|---|---|---|
| Plants of the World Online | https://powo.science.kew.org/ | Kew names, synonymy, distributions, descriptions |
| Kew name and synonymy resources | https://www.kew.org/science/collections-and-resources/data-and-digital/names-and-taxonomy | World Checklist of Vascular Plants and related resources |
| International Plant Names Index | https://www.ipni.org/ | Nomenclatural names and publications; not itself an accepted-name determination |
| World Flora Online | https://www.worldfloraonline.org/ | Taxonomic comparison; inspect the record's underlying lineage before treating it as independent |
| World Flora Online search | https://www.worldfloraonline.org/search?query= | Taxon search; record the resulting taxon URL |
| eFloras | https://www.efloras.org/ | Flora treatments |
| Flora of North America | http://floranorthamerica.org/ | North American descriptions and identification |
| USDA PLANTS | https://plants.usda.gov/ | Taxonomy and U.S. distribution |
| GBIF | https://www.gbif.org/ | Taxonomic datasets and occurrence records |
| GBIF API reference | https://techdocs.gbif.org/en/openapi/ | Programmatic data access |
| GBIF occurrence API | https://techdocs.gbif.org/en/openapi/v1/occurrence | Occurrence API candidate URL |
| GBIF species API | https://techdocs.gbif.org/en/openapi/v1/species | Species API candidate URL; the indexed API reference describes Species as deprecated in favor of Taxon |
| Integrated Taxonomic Information System | https://www.itis.gov/ | Taxonomic comparison; inspect the underlying source and concept |
| ITIS services | https://www.itis.gov/ws_description.html | Candidate machine-readable taxon records |
| Catalogue of Life | https://www.catalogueoflife.org/ | Taxonomic comparison; inspect contributing dataset lineage |
| Tropicos | https://www.tropicos.org/ | Nomenclatural and specimen discovery |
| World Plants | https://www.worldplants.de/ | Taxonomic comparison |
| Plant Ontology | https://www.plantontology.org/ | Anatomical terminology, not species-level evidence |
| Planteome | https://planteome.org/ | Plant anatomy and trait terminology |
| TRY Plant Trait Database | https://www.try-db.org/ | Trait-data discovery; check original dataset and applicability |

POWO/WCVP, GBIF, WFO and Catalogue of Life records can share underlying name datasets;
do not infer independence from different portals. Check the provenance of each specific
record. IPNI is a nomenclatural resource, not by itself a current accepted-name decision.

## British Columbia and Vancouver Island

Use provincial evidence for native, introduced, naturalized, invasive, and conservation
status. An observation or absence from a database alone does not establish local presence
or absence.

| Resource | URL | Use |
|---|---|---|
| E-Flora BC | https://linnet.geog.ubc.ca/biodiversity/eflora/ | Provincial identification and distribution |
| E-Flora species search | https://linnet.geog.ubc.ca/DB_Query/QueryForm.aspx | Find individual atlas records |
| BC Species and Ecosystems Explorer | https://a100.gov.bc.ca/pub/eswp/ | Species and conservation status |
| BC priority invasive plants | https://www2.gov.bc.ca/gov/content/environment/plants-animals-ecosystems/invasive-species/priority-species/priority-plants | Provincial invasive plant guidance |
| Native Plant Study Group | https://www.npsg.ca/ | Regional native-plant education |
| Garry Oak Ecosystems Recovery Team | https://www.goert.ca/ | Garry oak ecosystems and restoration |
| KPU Plant Database | https://plantdatabase.kpu.ca/ | Plant identification and horticultural descriptions |
| Satinflower Cotyledon Library | https://satinflower.ca/pages/cotyledon-library | Regional native-plant information from a nursery |
| BC plant health | https://www2.gov.bc.ca/gov/content/industry/agriculture-seafood/animals-and-crops/plant-health | Provincial plant health and pest resources |
| BC Conservation Data Centre | https://www2.gov.bc.ca/gov/content/environment/plants-animals-ecosystems/conservation-data-centre | Provincial species status discovery |
| E-Flora data documentation | https://linnet.geog.ubc.ca/biodiversity/eflora/data.html | Underlying records and limitations |
| Pacific Northwest Herbaria | https://www.pnwherbaria.org/ | Regional specimen discovery |
| UBC Herbarium | https://botany.ubc.ca/herbarium/ | Specimen collections |
| Species at Risk Public Registry | https://species-registry.canada.ca/ | Federal species and legal status |
| iNaturalist observations | https://www.inaturalist.org/ | Observations, not automatic proof of native status |

## Climate, hardiness, and frost

### Current map and station evidence audit

On 2026-11-28, a GitHub Actions source-capture job retrieved the official
[Plant Hardiness Zones of Canada dataset](https://open.canada.ca/data/en/dataset/adda404d-93e4-48e9-b6bf-5d1d3952ff22)
landing page, which describes a fourth edition based on 1991–2020 averages and seven
climate variables and a separate USDA extreme-minimum-temperature approach. The captured
HTML SHA-256 is `98cb3e9e4e6dc05e212cd212f9834bfe628bac32b55b76e63672ef512d6f1390`;
the [workflow artifact](https://github.com/smokydastona/gardening/actions/runs/46199091186)
contains the snapshot and access manifest. No Errington coordinate sample or zone is
captured: the map layer must still be retrieved and sampled.

The capture job also retrieved the BC vegetable guide, Vancouver Island guide, WSU
vegetable handbook, and Nanaimo 1981–2010 climate-normal page. The NRCan hardiness site
failed certificate verification and the selected Oregon page returned HTTP 404; the job
correctly reported failure despite uploading the successful snapshots. A
[subsequent capture](https://github.com/smokydastona/gardening/actions/runs/46201059473)
retrieved the replacement OSU vegetable gardening publication on 2026-11-28 (HTML
SHA-256 `dd1613b6207857a69328525b0b877ce6db03c2bca1592a5bf7152e95521454e2`);
the NRCan hardiness site still failed certificate verification. Those pages require
claim-by-claim assessment and do not by themselves validate the planting charts.

Dispatch `build-encyclopedia.yml` with `capture_sources=true` and download the
`research-source-snapshots` artifact. Each run records source URL, access time, content
type and SHA-256; failed retrievals remain visible in the manifest and fail the job.
The same job generates `chart-source-review.json`: it checks snapshot hashes, flags
unmatched or repeated OCR names, and finds exact common-name mentions for review. These
mentions are discovery leads, not verified claims or planting dates. Every row still
requires image, source-context, regional applicability, and timing review. The existing
OCR summaries are not hash-bound to their images and must be checked before use.
Run locally with `python review_chart_sources.py --snapshots build/research-snapshots`
after a capture; use `--output` to select a different report path.

The user also supplied a [PlantMaps BC hardiness page](https://www.plantmaps.com/en/ca/c/hz/province/british-columbia/plant-hardiness-zones)
and reported 8a for Courtenay and Campbell River and 8b for Duncan. The same source-capture
job retrieved the page on 2026-11-28 and confirmed those table entries, as well as Parksville
8a. Its HTML SHA-256 is
`6963ee92fde7580ee9ec59b14b92fe9352601455cbbb20dafdea5fe80bfca24e`. This is a secondary
presentation and not an Errington map extraction.

On the same date, the official ECCC 1991–2020 normals result pages were discoverable by
search but direct retrieval failed DNS resolution. No station result, climate normal, frost
probability, or source snapshot was captured. The nearest candidate station is not yet
established by comparative coordinates and exposure. Do not use a search snippet as
claim-level evidence.

| Resource | URL | Use |
|---|---|---|
| Canadian climate normals | https://climate.weather.gc.ca/climate_normals/ | Station climate normals |
| ECCC climate portal | https://climate.weather.gc.ca/ | Historical climate data |
| Historical data search, supplied URL | https://www.climat.meteo.gc.ca/historical_data/search_historic_data_e.html | Historical observations; hostname and redirect unconfirmed |
| Historical data search | https://climate.weather.gc.ca/historical_data/search_historic_data_e.html | Indexed alternative; live access unconfirmed |
| ClimateData.ca | https://climatedata.ca/ | Climate data and projections |
| Pacific Climate Impacts Consortium | https://pacificclimate.org/ | Regional climate research and datasets; distinguish projections from observations |
| Canadian plant hardiness | https://planthardiness.gc.ca/ | Canadian zone information |
| Canadian hardiness page | https://planthardiness.gc.ca/index.php?lang=en&m=15 | Interactive information candidate |
| Canadian hardiness dataset | https://open.canada.ca/data/en/dataset/adda404d-93e4-48e9-b6bf-5d1d3952ff22 | Canadian zones and data |
| Canadian hardiness atlas | https://atlas.gc.ca/PlantHardiness/plantHardinessZones.html | Map candidate |
| USDA plant hardiness | https://planthardiness.ars.usda.gov/ | U.S. zone system |
| USDA map creation | https://planthardiness.ars.usda.gov/pages/map-creation | Map methodology candidate |
| ECCC 1991–2020 station inventory | https://climate.weather.gc.ca/climate_normals/station_select_1991_2020_e.html?lstProvince=BC&searchType=stnProv | Candidate stations; compare location, elevation and completeness |
| ClimateBC | https://climatebc.ca/ | Modelled estimates; distinguish from station observations |
| BC Data Catalogue | https://catalogue.data.gov.bc.ca/ | Provincial geospatial dataset discovery |
| Canadian Digital Elevation Model | https://open.canada.ca/data/en/dataset/7f245e4d-76c2-4caa-951a-45d1d2051333 | Elevation dataset discovery, not site observation |

Record the system, time period, map resolution, location, station, elevation and limitations.
Canadian zones use multiple climate variables; USDA zones use average annual extreme minimum
temperature. Neither is a frost-date estimate. Compare geographically appropriate stations,
years, completeness and thresholds before proposing frost dates. The source-reported 8a/8b
conflict and April 15/October 15 anchors remain unresolved.

## Horticulture and propagation

Prioritize BC and Pacific Northwest guidance. Do not copy planting dates from other regions
without independent local justification.

| Resource | URL | Use |
|---|---|---|
| BC agriculture | https://www2.gov.bc.ca/gov/content/industry/agriculture-seafood/animals-and-crops | Provincial agriculture guidance |
| BC crop production | https://www2.gov.bc.ca/gov/content/industry/agriculture-seafood/animals-and-crops/crop-production | Provincial crop guidance |
| UBC Botanical Garden | https://botanicalgarden.ubc.ca/ | Regional botanical and horticultural knowledge |
| Master Gardeners Association of BC | https://www.bcmastergardeners.org/ | Regional practical gardening |
| Oregon State Extension | https://extension.oregonstate.edu/ | Pacific Northwest horticulture |
| Washington State Extension | https://extension.wsu.edu/ | Pacific Northwest horticulture |
| Cornell Gardening | https://gardening.cornell.edu/ | General growing and propagation |
| Royal Horticultural Society | https://www.rhs.org.uk/ | Plant profiles and cultivation |
| University of Minnesota vegetables | https://extension.umn.edu/vegetables | General vegetable growing |
| Utah State yard and garden | https://extension.usu.edu/yardandgarden/ | General horticultural guidance |
| PNW insect handbook | https://pnwhandbooks.org/insect | Pest identification and management research lead |
| PNW plant disease handbook | https://pnwhandbooks.org/plantdisease | Disease identification and management research lead |
| PNW weed handbook | https://pnwhandbooks.org/weed | Weed identification and management research lead |
| WSU Pacific Northwest Gardener's Handbook | https://csanr.wsu.edu/products/pacific-northwest-gardeners-handbook/ | Regional horticultural reference; check chapter and edition |
| WSU vegetable gardening | https://extension.wsu.edu/pnw-gardeners-handbook/chapter-7-vegetable-gardening/ | Regional growing guidance |
| OSU Growing Your Own | https://extension.oregonstate.edu/catalog/em-9027-growing-your-own | Regional vegetable gardening reference |
| BC soil nutrient management | https://www2.gov.bc.ca/gov/content/industry/agriculture-seafood/agricultural-land-and-environment/soil-nutrients | Provincial soil and fertility guidance |
| Canadian Soil Information Service | https://sis.agr.gc.ca/cansis/ | Soil data and surveys, not garden-specific test results |
| Cornell Composting | https://compost.css.cornell.edu/ | Composting research and education |
| BC irrigation and water | https://www2.gov.bc.ca/gov/content/industry/agriculture-seafood/agricultural-land-and-environment/water | Provincial water management guidance |
| Xerces pollinator conservation | https://www.xerces.org/pollinator-conservation | Pollinator habitat research leads |
| Pollinator Partnership guides | https://pollinator.org/guides | Regional pollinator guides; check geographic scope |

Check the date and source of each handbook entry. US pesticide guidance is not Canadian
registration or a Canadian label; check the current applicable Canadian product label and BC
requirements before proposing any treatment.

## Images, illustration, and rights

| Resource | URL | Use |
|---|---|---|
| Wikimedia Commons | https://commons.wikimedia.org/wiki/Main_Page | Media discovery |
| Commons plants | https://commons.wikimedia.org/wiki/Category:Plants | Plant photographs |
| CalPhotos flora | https://calphotos.berkeley.edu/flora/ | Botanical photographs |
| USDA PLANTS gallery | https://plants.usda.gov/gallery.html | Plant photographs; exact path unconfirmed |
| GBIF occurrence search | https://www.gbif.org/occurrence/search | Occurrence records and media |
| iNaturalist | https://www.inaturalist.org/ | Observations and reference photographs |
| iNaturalist API | https://www.inaturalist.org/api | Observation and media access |
| iNaturalist media reuse | https://help.inaturalist.org/en/support/solutions/articles/151000169918 | Inspect each individual image's licence |
| Pl@ntNet image licensing | https://docs.plantnet.org/en/reference/data-and-image-licensing/ | Inspect each individual image's licence and conditions |
| Openverse | https://openverse.org/ | Licensed media discovery |
| Openverse API | https://api.openverse.org/v1/ | Programmatic media discovery |
| Creative Commons licenses | https://creativecommons.org/licenses/ | License terms |
| Creative Commons chooser | https://creativecommons.org/chooser/ | License selection by rights holders |
| CC0 | https://creativecommons.org/public-domain/cc0/ | Public-domain dedication |
| CC license guidance | https://creativecommons.org/share-your-work/cclicenses/ | License conditions |
| Commons reuse guidance | https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia | File reuse and attribution |
| Kew collections | https://www.kew.org/science/collections-and-resources | Botanical and visual references |
| Royal Botanic Garden Edinburgh | https://www.rbge.org.uk/ | Botanical collections and research |
| Biodiversity Heritage Library | https://www.biodiversitylibrary.org/ | Historical botanical literature |
| BHL browse | https://www.biodiversitylibrary.org/browse | Historical material discovery |
| Botanical Art & Artists | https://www.botanicalartandartists.com/ | Illustration practice and visual reference |
| Commons botanical illustrations | https://commons.wikimedia.org/wiki/Category:Botanical_illustrations | Historical and contemporary illustration discovery |

Verify each asset's original source, creator, license, attribution, permitted use, and any
modification or share-alike restrictions. Do not assume all images on a portal share a
license. GBIF occurrence data and media may have separate terms; cite datasets and downloads
as required, including their DOIs where applicable. Review historic works' rights for the
intended jurisdiction. Consult [CalPhotos licenses](https://calphotos.berkeley.edu/licenses.html)
and [GBIF citation guidance](https://www.gbif.org/citation-guidelines). Record permissions
where necessary. Images and generated illustrations require independent identity and
anatomical review; a photograph or historical plate is not proof of a modern cultivar.
Check habit, leaves, flowers, fruits or seeds, roots or bulbs where useful, and distinguishing
features. Keep image approval separate from botanical verification, following
[illustration policy](ILLUSTRATION_POLICY.md).

## Research discovery and evidence provenance

These are discovery and methodology leads, not reviewed plant records or proof of source
independence. Obtain the exact paper, dataset, specimen or record and its applicable
rights before linking it to a claim.

| Resource | URL | Use |
|---|---|---|
| Crossref API | https://api.crossref.org/ | Publication metadata discovery |
| OpenAlex API | https://docs.openalex.org/ | Research discovery |
| Europe PMC API | https://europepmc.org/RestfulWebService | Literature discovery |
| PubMed | https://pubmed.ncbi.nlm.nih.gov/ | Biomedical literature discovery |
| DataCite | https://datacite.org/ | Dataset identifier metadata |
| W3C PROV | https://www.w3.org/TR/prov-overview/ | Provenance concepts |
| FAIR principles | https://www.go-fair.org/fair-principles/ | Research data stewardship |
| RO-Crate | https://www.researchobject.org/ro-crate/ | Research object packaging |
| BagIt | https://www.loc.gov/preservation/digital/formats/fdd/fdd000362.shtml | Data transfer and preservation format |
| Biodiversity Heritage Library rights | https://about.biodiversitylibrary.org/help/copyright-and-reuse/ | Assess rights of individual historical works |

For each claim, retain its exact source, locator, supporting passage, dates, source
lineage and rights assessment. Compare directness, authority, independence, recency and
geographic applicability separately. A database record, citation count, working URL or
hash alone does not establish a claim. A lack of documented lineage is not independence.

## Candidate visual analysis and generation tools

| Resource | URL | Use |
|---|---|---|
| BioCLIP | https://github.com/Imageomics/bioclip | Candidate biological image classification |
| Pl@ntNet identification API | https://my.plantnet.org/doc/api/identify | Candidate identification; access and terms must be checked |
| DINOv2 | https://github.com/facebookresearch/dinov2 | Visual similarity research |
| SAM 2 | https://github.com/facebookresearch/sam2 | Segmentation research |
| PlantNet-300K | https://github.com/plantnet/PlantNet-300K | Dataset discovery; inspect each use and licence |
| OpenAI image generation | https://developers.openai.com/api/docs/guides/image-generation | Image generation workflow discovery |
| Google image generation | https://ai.google.dev/gemini-api/docs/image-generation | Image generation workflow discovery |
| ComfyUI | https://github.com/Comfy-Org/ComfyUI | Reproducible image workflow discovery |
| Inkscape | https://inkscape.org/ | Vector artwork editing |
| Fiji/ImageJ | https://imagej.net/software/fiji/ | Image analysis |

Model suggestions are not taxonomic, anatomical or rights approval. Independently reviewed
real reference images, not the generated artwork itself, are needed for meaningful
evaluation. Check model, dataset and image rights and any data-transfer conditions before
using an external service. No listed tool is enabled, installed or approved by this catalogue.

## Accessibility and PDF publication

| Resource | URL | Use |
|---|---|---|
| WCAG 2.2 | https://www.w3.org/TR/WCAG22/ | Accessibility criteria |
| WCAG quick reference | https://www.w3.org/WAI/WCAG22/quickref/ | Practical checks |
| W3C WCAG overview | https://www.w3.org/WAI/standards-guidelines/wcag/ | Standards guidance |
| veraPDF documentation | https://docs.verapdf.org/ | PDF validation |
| veraPDF validation | https://docs.verapdf.org/validation/ | PDF/A and PDF/UA validation |
| PDF Association | https://pdfa.org/ | PDF standards and guidance |
| Adobe PDF accessibility | https://www.adobe.com/accessibility/pdf.html | Accessible PDF guidance |
| SIL Open Font License | https://openfontlicense.org/ | Font license reference |
| Google Fonts | https://fonts.google.com/ | Font discovery; verify each font's license |

Use automated validation with the applicable PDF profile and separately conduct human
accessibility and visual inspection. A machine pass does not prove accessibility or layout
quality. Record the font's actual license and any redistribution obligations.

## Engineering and reproducible builds

| Resource | URL | Use |
|---|---|---|
| Python | https://docs.python.org/3/ | Language and standard library |
| Python CSV | https://docs.python.org/3/library/csv.html | CSV handling |
| JSON Schema | https://json-schema.org/ | Structured data validation |
| python-jsonschema | https://python-jsonschema.readthedocs.io/ | Python schema validation |
| pytest | https://docs.pytest.org/ | Tests |
| Ruff | https://docs.astral.sh/ruff/ | Lint and formatting |
| GitHub Actions | https://docs.github.com/en/actions | CI |
| Actions workflow syntax | https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax | Workflow configuration |
| GitHub Pages | https://docs.github.com/en/pages | Potential online publication |
| ReportLab | https://docs.reportlab.com/ | PDF generation |
| pypdf | https://pypdf.readthedocs.io/ | PDF inspection |
| Pillow | https://pillow.readthedocs.io/ | Image processing |

## Candidate-only botanical research campaign

The resumable research client is in `src/gardening/research/`. Run the full local inventory
without network access using:

```sh
.venv/bin/python tools/research/research_all_plants.py --offline --all-batches --batch-size 10
.venv/bin/python tools/research/export_research_report.py
.venv/bin/python tools/research/verify_candidate_separation.py
```

Online research is opt-in. The `Botanical Research Campaign` workflow runs bounded batches
against public GBIF, ITIS, iNaturalist, Crossref, and OpenAlex APIs; it preserves response
hashes, request metadata, failures, checkpoints, and candidate records. API discovery results
are metadata leads, not inspected sources or claim evidence. POWO, WFO, and specialist
regional authorities are explicitly marked for manual review because this client does not
use undocumented APIs. No search-engine scraping, access-control circumvention, taxonomy
adjudication, source promotion, photo approval, or illustration authorization is performed.

Use the workflow's `single`, `named_batch`, `failed_only`, `taxonomy_conflicts`,
`missing_morphology`, or `missing_regional` modes for targeted work. Each workflow run
uploads a retained research artifact. `Botanical Research Recovery` accepts the originating
workflow run ID and resumes the checkpoint from that artifact. `Botanical Network
Diagnostics` tests configured public endpoints independently; connectivity does not verify
content. Run `.venv/bin/python tools/research/credential_preflight.py` only in the protected `copilot`
environment to test optional image-provider secrets without displaying their values.

### Recovery and offline capture

Campaign artifacts retain HTTP snapshots and provider cooldowns, including after failed
runs. Recovery restores them and retries unresolved providers only. Previously successful
provider records and their original retrieval times remain unchanged; malformed JSON is
re-fetched rather than repeatedly replayed from cache. Checkpoints keep separate pending
`failed_requests` and append-only `failure_history`, including recovered failures. The
selected plant list is fixed for a run, so recovering earlier batches cannot skip later
plants.

```sh
.venv/bin/python tools/research/resume_research.py RUN_ID --all-batches --retry-failed
gardening research capture-source --source-id kew-record --title "Species record" \
  --url EXACT_INSTITUTIONAL_URL --locator "Exact record text" --offline
```

Offline source capture never opens a network connection. It requires an existing cached
HTTP 200 response with matching URL, body SHA-256, length and timestamp metadata; missing or
corrupt snapshots fail explicitly. An expired snapshot is marked stale, and its original
retrieval/access dates are retained. Offline replay is not new verification. The existing
all-plant `--offline` command remains a local candidate inventory, not a live research run.

### Permanent research archive

Temporary capture and Actions artifacts are not the project archive. When an exact source
is worth retaining, establish that the specific material may be redistributed in this
public repository; public accessibility, institutional status, and a screenshot or generated
DOM are not permission. Record the licence or permission, exact terms URL, required attribution,
and why those terms cover this material. If rights are uncertain or prohibit public
redistribution, do not archive or commit the content; retain only permissible metadata and
seek permission or a suitable alternative.

The [gardening reference catalogue](GARDENING_REFERENCE_CATALOG.md) records distinct
publisher leads, checked access, selected PDF hashes and outstanding rights questions;
it is a catalogue rather than an offline archive or claim verification.

```sh
gardening research capture-source --source-id source-1 --title "Record title" \
  --url EXACT_INSTITUTIONAL_URL --locator "Exact record text"
gardening research archive add \
  --record build/research/source-captures/source-1.json \
  --license "VERIFIED LICENCE OR PERMISSION" --license-url HTTPS_TERMS_URL \
  --attribution "REQUIRED ATTRIBUTION" --rights-basis "WHY REDISTRIBUTION IS PERMITTED"
gardening research archive list --source-id source-1
```

The add command prints a dossier-ready source object with its permanent snapshot path;
copy it into `assessment_sources` and add claim-specific citations separately. It writes the
full captured UTF-8 bytes under `research/archive/objects/<sha256>.txt` and records their
exact URL, publisher, original retrieval date, hash, locator, capture method, and documented
redistribution basis in `research/archive/index.json`. Check and commit both the index and
object; a local write or Actions artifact is not a permanent published asset until committed.
Each source ID may have multiple hash-distinct versions. Prior versions are never overwritten.
`archive list` checks the archive offline and exposes every indexed version and its rights
metadata. A source must still be individually assessed for applicable claim support; the
archive does not verify its botanical interpretation, authenticity, licence, or legal basis.
Promotions are serialized with `build/research/archive.lock`; if an interrupted process leaves
the lock behind, confirm no promotion is running before removing that specific empty directory.

`gardening validate` and the normal build check every indexed object and its metadata offline,
rejecting changed, missing, duplicate or unindexed objects. They do not download missing
objects or silently refresh them. Intentional updates must be captured and added as new
versions, then reviewed and committed; do not rewrite old hashes to disguise changes.
The existing archive starts empty: discovery results, inaccessible responses, and source
files without documented redistribution rights have not been promoted. Previously checked-in
`research_evidence/relay/` records remain separate historical candidate data.

### Optional JavaScript rendering

Use Chromium only when an exact institutional page requires JavaScript:

```sh
.venv/bin/python -m pip install -e '.[browser]'
.venv/bin/python -m playwright install chromium
gardening research capture-source --source-id rendered-record --title "Species record" \
  --url EXACT_INSTITUTIONAL_URL --locator "Visible record text" --render
```

`--render` is explicit, never an automatic fallback after HTTP denial. It uses an isolated
Chromium context, ordinary TLS validation, and read-only HTTPS requests on the same origin;
cross-origin assets, non-GET requests, redirects and service workers are blocked. A page
requiring those resources fails rather than weakening the restrictions. No rotating
proxies, CAPTCHA solving, login reuse or access-control workarounds are provided. Browser
errors and provider denials remain failures.

Rendered DOM snapshots record the browser version and `capture_method: browser_dom`, and
use a separate `http-cache/rendered/` cache rather than impersonating raw HTTP responses.
Combine `--render --offline` to replay an existing rendered snapshot without launching
Chromium. Both capture routes produce unassessed source records; claim assessment and
independent final artwork approval remain separate.

Machine-readable campaign and blocker reports are generated in `reports/`; plant-specific
reports are written to `research/plant_reports/`, and candidate records/checkpoints are kept
under `research/candidate_records/` and `research/research_runs/`. The image review queue
reports only unresolved identity, licence, AI-input permission, and reference-view decisions;
hash-bound source metadata can clear these automatically when all identity and permission
checks pass. Legacy dossiers retain their named-human source and taxonomy review gate.
Schema-v1 dossiers can pass deterministic claim-level assessment without blanket human
approvals; only material uncertainties and conflicts enter targeted review. All generated
artwork still needs independent human botanical comparison, art-direction review and
publication-rights approval.
| pre-commit | https://pre-commit.com/ | Optional developer checks |
| GitHub code security | https://docs.github.com/en/code-security | Security tooling guidance |

## Verification matrix

These are research starting points, not proof of independence or agreement. Check the
underlying sources and taxonomic concepts: aggregators can reuse an authority's data.

| Claim or output | Primary evidence | Cross-check |
|---|---|---|
| Accepted scientific name | POWO / WCVP | WFO; record disagreements |
| BC native distribution | E-Flora BC | GBIF records, with provenance and limitations |
| Invasive status | BC government | E-Flora BC |
| Plant hardiness | NRCan, with named system and period | Local climate evidence, not an equivalent zone calculation |
| Frost dates | ECCC daily observations | Compare appropriate nearby stations |
| Growing requirements | BC or university extension | Botanical institution |
| Local planting advice | BC / Pacific Northwest extension | Original local calendar as a qualified source, not independent validation |
| Botanical illustration | Verified plant descriptions | Independently sourced photographs and human review |
| Image rights | Original asset rights statement | License terms and attribution requirements |
| PDF accessibility | Applicable automated PDF checks | Human accessibility and visual inspection |
| Build correctness | pytest and CI | Rebuild from a clean checkout |

## Recording claim-level evidence

Use the existing [`claims/CLAIM_SOURCES.csv`](../claims/CLAIM_SOURCES.csv): add a row for
each specific claim and source, linked to the stable `plant_id` when applicable. Record the
exact claim, title, organization, author, record URL or repository path, publication date
if known, actual access date, page or section, evidence type, geographic applicability,
confidence, reviewer, review date, status, and notes. In notes identify related cross-check
rows, agreements or conflicts, source limitations, and whether the evidence is suitable for
publication and why. Preserve unknown fields as unknown; never invent dates or reviews.

A candidate in this library is not a claim citation. Do not mark a claim verified until
the exact sources have actually been examined, applicability and independence evaluated,
conflicts resolved or explicitly retained, and the appropriate human review completed.
Keep taxonomy, cultivar, profile, timing and illustration statuses separate. The existing
Arugula conflict is unresolved. This library does not verify the 137 plant records or
approve the publication.

## User-provided source-access snapshot

The following classifications were supplied by the user on 2026-11-28. No access logs or
claim-level excerpts accompanied the report, and the URLs were not independently fetched
during this update. “Reachable” records reported URL access only; it does not establish
content quality, support for a particular claim, source independence, local applicability,
or reuse rights. Review the exact page and record evidence before citing a claim.

| Source | URL or repository path | Reported access status | Appropriate use and limits |
|---|---|---|---|
| Errington Master Plan | [`ERRINGTON_MASTER_PLAN.md`](../ERRINGTON_MASTER_PLAN.md) | Confirmed reachable; repository file | Project specification and source hierarchy, not independent climate or botanical evidence. |
| Errington full calendar transcription | [`ERRINGTON_CALENDAR_FULL_TEXT.md`](../ERRINGTON_CALENDAR_FULL_TEXT.md) | Confirmed reachable; repository file | Transcription of the supplied local calendar, not independent confirmation of its climate or planting claims. |
| *Botany Illustrated: Introduction to Plants, Major Groups, Flowering Plant Families*, 2nd ed. | [User-provided OneDrive PDF](https://onedrive.live.com?cid=870D0757124A49BA&id=870D0757124A49BA%21sebc6f82381d8400abed32cd56da45dad&EntityRepresentationId=490e7404-5a2f-4f9b-b604-18b10c2c0690) | User reports the PDF was opened and its contents and bibliography reviewed; the book is not checked into this repository | General botany foundations and classification. Cite the relevant page; it does not establish Errington-specific growing dates or recommendations. Confirm bibliographic details and permissions for any reproduced material. |
| “When to Plant Vegetables in BC” | https://agripure.org/articles/when-to-plant-vegetables-in-bc | User reports reachable | Secondary BC crop-timing lead. Review authorship, evidence, methods, and applicability to Central Vancouver Island before using. |
| British Columbia Hardiness Zones | https://www.plantmaps.com/en/ca/c/hz/province/british-columbia/plant-hardiness-zones | User reports reachable and identifies NRCan 1991–2020 data | Secondary presentation; compare with the official Canadian dataset and methodology rather than treating this page as the authority. |
| Gardening & Growing Food on Vancouver Island | https://islandparadise.ca/gardening-growing-food-vancouver-island | User reports reachable | Regional secondary guidance; verify individual claims and geography. |
| Alternate Island Paradise URL | https://islandparadise.ca/gardening-growing-food-vancouver-island.html | Partially checked; user reports it may mirror the preceding page, but no line-by-line comparison | Do not count as an independent corroborating source unless duplication and provenance are assessed. |
| Kew Plants of the World Online | https://powo.science.kew.org/ | Not retrieved in the user's reported audit | Candidate taxonomic authority; retrieve the relevant taxon record and compare its concept and synonyms. |
| USDA GRIN Taxonomy | https://npgsweb.ars-grin.gov/gringlobal/taxon/taxonomysearch | Not retrieved in the user's reported audit | Candidate taxonomic resource; use a taxon-level record, not the search homepage. |
| Royal Horticultural Society | https://www.rhs.org.uk/ | Not retrieved in the user's reported audit | Candidate horticultural reference; locate and assess the exact plant or topic page. |

For official Canadian hardiness data, start with the [Government of Canada's Plant
Hardiness Zones dataset](https://open.canada.ca/data/en/dataset/adda404d-93e4-48e9-b6bf-5d1d3952ff22)
already listed above, and document the map edition and method. The user's access snapshot
does not independently verify that dataset or resolve the supplied Errington calendar's
Zone 8a/8b discrepancy.

## Network relay (restricted-network fallback)

When direct retrieval fails (DNS, proxy, firewall) but the GitHub API is reachable, run the
retrieval on a GitHub-hosted runner and pull the raw results back:

```bash
gardening research relay taxonomy                      # GBIF candidates for all plants
gardening research relay fetch URL [URL ...]           # any http(s) pages or APIs
gardening research relay validate                      # candidate-link check
gardening research relay pull REQUEST_ID               # collect an earlier/--no-wait request
gardening research relay pull REQUEST_ID --legacy      # previously committed relay records
```

`.github/workflows/research-relay.yml` stages raw retrievals as GitHub Actions artifacts,
not commits to `main`. The CLI finds the uniquely named artifact, downloads it to
`build/research/relay/<request_id>/`, and checks recorded body hashes before exposing files.
It refuses to overwrite an existing output or choose between duplicate artifact names. Artifact
access requires Actions read permission and artifacts expire according to repository retention
policy; an expired or missing artifact is not a permanent archive. Previously committed records
remain available with `--legacy`. The workflow must exist on the default branch (or pass
`--ref`), and it also runs monthly for GBIF. Per-URL failures remain in `index.json` and cause
the CLI to return failure after preserving the diagnostic output. Relay output is untrusted
retrieval data, not verified evidence or permission to redistribute; use the existing source
capture and archive review process for deliberate promotion.

The relay's URL and raster retrieval paths do not yet guarantee protection against private
network destinations or DNS rebinding. Run only trusted URLs and do not expose dispatch to
untrusted users until those paths enforce destination restrictions at connection time.
