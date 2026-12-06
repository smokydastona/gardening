# Data dictionary

## Source records

### `claims/CLAIM_SOURCES.csv`

Claim-level source evidence, with separate rows for individual sources. Every claim must
identify its source URL, ISO 8601 access date, citation location (page/section or exact
supporting passage), and verification status. Record scope (`plant` or `project`), source
identifier/version/hash, geographic applicability, evidence quality, independent-source
group, contradictions, and review details. Plant-scoped claims require a valid `plant_id`;
project-scoped claims leave it blank. Missing access dates or citation locations are audit
blockers, not permission to infer or invent them. Do not reconstruct quotations from a title,
search result or API match. Use notes to connect
cross-checks, limitations and publication suitability. See [research library](RESEARCH_LIBRARY.md);
a listed candidate source is not itself a verified claim. Each row must align with the CSV
header; the data-model validator rejects rows with missing or extra cells.
`source_sha256` identifies an archived source snapshot, not the claim file. Do not assign an
independence group until shared authorship or underlying evidence has been assessed.
`contradicts_claim_ids` uses semicolon-separated claim IDs.

### Automated dossier source lineage

Schema-v1 `assessment_sources` can record `independent_source_group` (a reviewed group
identifier), `source_lineage` (a non-empty list of underlying publication or dataset IDs),
and `independence_assessment` (the rationale for the grouping). The version-2 assessment
policy requires a corroborating pair for each supported claim, including distinct publishers,
groups, publication IDs and hashes, and non-overlapping lineage identifiers. It records
`claim_corroboration` per claim in its output. These fields describe assessed provenance;
they are not auto-populated from hostnames, and their presence does not prove independence.
Missing or unknown values fail closed for automated eligibility.

### Standards informing the evidence schema

The claim-source schema is informed by, not derived from, FAIR Principles, Dublin Core
terms, the DataCite Metadata Schema, the ICN, the ICNCP, and ISHS cultivar registration.
These standards justify the fields conceptually; they do not define this schema's structure.
Only the wording below was checked against the retrieved pages (owner-reviewed 2026-11-28);
cite these as given and do not paraphrase them as quotations.

| Source | URL | Usable wording |
|---|---|---|
| FAIR principles | https://www.go-fair.org/fair-principles/ | "(Meta)data are assigned a globally unique and persistent identifier" |
| FAIR R1.2 | https://www.gofair.foundation/fair-principles/r1-2-metadata-associated-detailed-provenance | "(Meta)data are associated with detailed provenance" |
| DCMI Metadata Terms | https://www.dublincore.org/specifications/dublin-core/dcmi-terms/ | Listed terms only (creator, date, identifier, publisher, provenance, references, source); not a sentence |
| DataCite overview | https://msi.dublincore.org/standards/datacite-metadata-schema/ | "requiring properties such as identifier, creator, title, publisher, and publication year" |
| ICN (Melbourne) | https://www.iapt-taxon.org/melbourne/main.php | Table-of-contents headings "CHAPTER VI. Citation" and "SECTION 1. Author citations" |
| ICN Art. 46 | https://www.iapt-taxon.org/icbn/frameset/0050Ch4Sec3a046.htm | "it may be desirable ... to cite the author(s) of the name concerned" |
| ICNCP 9th ed. | https://www.production.publicgardens.org/wp-content/uploads/2018/09/scriptahorticulturae18.pdf | Section references only: "Article 2: The cultivar", "Article 21: Names of cultivars" |
| ISHS ICRA | https://www.ishs.org/scientific-structure/cmnr-cultivar-registration/ | "The scheme operates under the International Code of Nomenclature for Cultivated Plants (ICNCP)." and "The ICRA will check each new epithet to ensure that it has not been used before" |

### `plant_registry.csv`

The 137-row working plant inventory. Existing names, taxonomy values, and notes are retained
as recorded. `display_name` is the current human-readable label; it is not guaranteed to be
a resolved taxon. Existing `verification_status` values are historical and must not be used
to infer verification.

### `errington_calendar_entries.csv`

The 359-row transcription of calendar content. `month`, `page_type`, `section`,
`page_number`, `plant_text`, `plant_normalized`, and `row_text` identify the source
transcription. `indoor_sow`, `direct_sow_or_transplant`, and `harvest_bloom_action` are
transcribed text columns, not normalized gardening advice.

## Derived registers

### `plant_verification_register.csv`

One row per stable `plant_id` (`plant-` plus a normalized common-name slug). Source
attribution and review states are independent. `botanical_name_as_recorded` and
`family_as_recorded` preserve existing values but are unverified. `source_status`,
`taxonomy_status`, `cultivar_status`, `profile_status`, `timing_status`, and
`illustration_status` must not be collapsed into one status.

### `calendar_actions.csv`

One row per source calendar entry. It records source ID/title/path, author and publication
date status, access date, page, evidence type, verbatim row, editorial interpretation,
confidence, and verification state. `source_transcription` preserves the full source row;
`action_types` is a mechanical keyword classification and may be `unclassified`.
`interpretation_status` explicitly distinguishes the transcription from a recommendation.
`grouped_plant_text=true` means the source row names more than one plant; it is not mapped to
individual plant timing.

Action vocabulary: `indoor-sowing`, `direct-sowing`, `transplanting`,
`succession-sowing`, `harvesting`, `flowering`, `pruning`, `dividing`,
`propagation`, and `seasonal-maintenance`. Action classification is generated and remains
unreviewed.

### `calendar_review.csv`

Rows requiring editorial review because a name is grouped, no exact single-plant ID exists,
an action could not be classified, or a required section is absent. `page_number` points to
the locally supplied calendar PDF.

### `plant_illustrations/illustration_manifest.csv`

One row per stable plant ID. A filename is a naming suggestion only; it is not an
image-to-plant association. Creator, license, generation, review, and approval are recorded
independently. No image may be embedded as approved unless `approval_status=approved` and
the exact asset exists, its plant identity matches the stable ID, and its hash-bound
human-review sidecar passes validation. Builds preserve existing manifest entries; an
orphaned ID or unexpected manifest columns cause an error rather than discarding review data.

### `reports/AI_PAGE_VISUAL_INSPECTION.csv`

One record per AI-screened PDF page, identifying the PDF hash, page number, preview path
and hash, AI reviewer label, inspection date, anomaly-screen result, and explicit
`NOT_APPROVED` publication decision. The inventory accepts a record only when it uniquely
matches a current PDF page and its validated preview. This register is supplemental
mechanical evidence: it must never increment the human-inspected or approved page counts.

## Generated files

`plant_registry_enriched.csv`, `ERRINGTON_MONTHLY_REFERENCE.md`,
`ERRINGTON_PLANT_CATALOG.md`, `calendar_actions.csv`, verification reports, and PDFs are
derived outputs. Regenerate them from retained sources and scripts; never edit generated
outputs as the sole location of a source correction.
