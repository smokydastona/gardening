# Botanical verification

## Identity hierarchy

The registry distinguishes a `display_name` from an accepted botanical name. `plant_id` is the
permanent primary identifier. Recorded Latin names and families are candidates until examined
against claim-level evidence.

## Verification dimensions

- **Taxonomy:** accepted name, authority, source URL, date checked.
- **Cultivar:** cultivar or group identity and applicable source.
- **Profile:** botanical description and growth characteristics.
- **Horticultural:** propagation, soil, water, spacing, pests, and management.
- **Timing:** plant-specific or regional timing.
- **Illustration:** subject, provenance and license; automated evidence can authorize candidates,
while final botanical comparison and publication approval remain human-reviewed.

Valid states are `unreviewed`, `research_required`, `partially_verified`, `verified`,
`conflicting_evidence`, `insufficient_evidence`, and `not_applicable`.

## Claim evidence

Substantive claims use `claims/CLAIM_SOURCES.csv`. A source in the repository or the web
does not support a claim until the relevant record is examined and linked to the exact claim.
The Arugula pair of POWO and WFO records is retained as `conflicting-evidence`, not resolved
by preference.

## Risk-based automated assessment

Evidence dossiers may opt into schema version `assessment_schema_version: 1`. Candidate
discovery records remain separate and never count as evidence. Each `assessment_sources`
entry identifies an exact official record URL, publisher, title, source locator, access date,
retrieval method/status, final URL, content type, local snapshot path, SHA-256, adapter, and
publication ID. Supported institutional publishers and their permitted claim scopes are
allow-listed in `gardening.research.assessment`; a hostname alone never establishes support.
The `quoted_evidence_v1` adapter requires the cited locator and exact excerpt to occur in
the hash-verified source snapshot. Claim citations record the observed value, and the engine
checks it against the dossier value and other cited publishers. The `gbif_taxon_v1` adapter
reads the exact GBIF Backbone record fields directly.

Use `gardening research capture-source --source-id ID --title TITLE --url URL --locator TEXT`
to retrieve an exact allow-listed institutional page. It writes a temporary response snapshot
and unassessed metadata under `build/research/source-captures/`; failed retrievals and redirects
are explicit errors. After documenting permission to redistribute the actual content, use
`gardening research archive add` to promote it to the tracked, hash-verified
`research/archive/` and copy the printed archived source record into the dossier. See
[permanent research archive](RESEARCH_LIBRARY.md#permanent-research-archive) for commands
and rights limitations. Commit both the archive index and object. Add claim-specific
quotations to the dossier, then run
`gardening research assess` to refresh the campaign, blocker, taxonomy, source-integrity,
image, and per-plant reports. Capturing or archiving a source does not accept its claims.

`assessment_claims` records taxonomy, morphology, safety, and ecology claims with the exact
value and source citations. `trait_applicability` distinguishes documented, unsupported,
unknown, conflicting, and not-applicable morphology; a not-applicable trait still needs a
source citation. No missing value is inferred. Unsupported non-critical morphology is
excluded from illustration prompts; the four critical illustration traits and unresolved
safety/ecology claims block eligibility.

Classification is deterministic:

| Tier | Rule | Result |
|---|---|---|
| 1 — strong | Exact taxon and every applicable morphology field are sourced; taxonomy and critical morphology claims have independent publishers; risk claims are resolved; image identity, integrity, usage rights, and required views pass | Publication eligible and illustration candidate may be generated |
| 2 — adequate | At least one authoritative source supports the exact taxon, each critical illustration claim and each risk claim; non-critical unknown details are omitted; no material conflict or unresolved photo-rights/identity issue exists | Qualified publication; illustration only if its used details and references pass |
| 3 — insufficient | Taxonomy is unresolved, sources conflict, a critical/risk claim lacks support, or a proposed reference has unresolved identity, integrity, or rights | Targeted review queue; no automatic authorization |

The assessment stores its classification, confidence label, morphology completeness, accepted
claims, per-source integrity results, image issues, blockers, and targeted review queue. This
is a deterministic check of captured provenance, source scopes, citations, and recorded claim
values; it does not independently prove that an interpretation of prose is botanically
correct. Claims should therefore be entered from the cited passage without paraphrasing
unsupported detail. A Tier 1/2 assessment authorizes evidence use only: generated artwork
still requires the independent botanical comparison, mandatory art-direction review, and
publication-rights approval. Legacy dossiers continue to use their existing human-reviewed
gate until migrated to this schema.
