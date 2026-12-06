# Errington Gardening Encyclopedia — Editorial Implementation Specification

**Status:** Implementation specification; not evidence of completed editorial, scientific,
artwork, rights, accessibility, or publication review.

**Applies to:** The five-volume set and `Errington_Complete_Gardening_Handbook.pdf`.

**Release state:** `NOT_READY` until every applicable gate below is satisfied.

This specification turns the submitted expert editorial review into a controlled redevelopment
brief. The review's page references, scores, and examples are leads to verify against the exact
source edition and rendered pages; they are not scientific findings, approved corrections, or
permission to overwrite source records. Existing design, evidence, and release policies remain
authoritative unless deliberately amended and reviewed.

## 1. Editorial objective

Develop the existing material into one coherent, readable, scientifically responsible
encyclopedia for gardeners in Errington and central Vancouver Island. Preserve useful prose,
stable plant IDs, original source material, evidence history, reviewer decisions, approval
states, checksums, and the established pre-owned-book visual theme.

The five volumes may retain distinct reference functions, but should share the same editorial
voice, terminology, navigation logic, visual system, and transparent evidence conventions.
A successful PDF build, automated score, AI review, or clean test run is not by itself evidence
that the book is enjoyable, scientifically reliable, or ready to publish.

This is an implementation specification, not authorization to assert unsupported botanical or
local claims, fabricate citations or approvals, or remove unresolved material. Where evidence is
insufficient, qualify, omit, or withhold the claim and record the reason.

## 2. Source of truth and preservation

Before revising a passage or design:

1. Identify the exact source file, stable record ID, output edition, PDF hash, component, and
   page or section.
2. Read the current source, applicable policy, evidence record, and any prior decision. Verify
   review page references against the current PDF; pagination may have changed.
3. Distinguish source fact, botanical interpretation, general horticultural guidance, regional
   evidence, editorial explanation, and unresolved status.
4. Make changes in authoritative source files or generators, not only in generated PDFs or
   reports. Preserve protected files and refresh source manifests only for intentional,
   reviewed source edits.
5. Record what changed and why; retain consequential prior decisions and superseded evidence.

Do not silently reclassify `pending`, `candidate`, `AI-reviewed`, `verified`, `approved`, or
`publication eligible` records. These states are not interchangeable. Automated consistency
checks can propose issues; only the designated evidence and review gates can establish their
respective outcomes.

## 3. Editorial standards

### 3.1 Voice and reader

Write for a gardener making a real decision at a bed, greenhouse, orchard, or workbench. Use
the editorial principle already present in the manuscript: *“Write for a gardener standing
beside the bed, not for a committee reviewing a risk register.”*

The voice should be knowledgeable, warm, direct, observant, and precise. Explain why an action
matters, not only what to do. Use plain language without disguising uncertainty or flattening
botanical distinctions. Address general gardeners respectfully; do not imply that one local
climate, garden, or growing method applies everywhere in the region.

Vary sentence and paragraph structure naturally. Use imperatives where they help, explanations
where reasoning matters, and observation or examples where they teach. Avoid template-like
repetition, formulaic paragraph openings, repeated restatement of the same precaution, and
repeated use of “Errington:” as a mandatory profile field.

Integrate regional references into natural prose only where supported. Do not add a local
claim merely to make a paragraph appear locally adapted.

### 3.2 Qualification hierarchy

Use the lightest qualification that accurately conveys the evidence state, and put recurring
methodological explanations in a concise, well-designed “How to read this volume” note.
Do not repeat full disclaimers in each paragraph.

| Content | Required treatment |
|---|---|
| Well-supported botanical fact | State clearly and cite its appropriate source in the technical apparatus. |
| General horticultural practice | Explain normally; qualify important variation by species, site, or conditions. |
| Errington-specific evidence | Name what was observed, where it applies, its source, and its limits. |
| Provisional regional guidance | Label as provisional at the point of use; do not present as a verified boundary or guarantee. |
| Unresolved name, claim, or safety issue | Withhold or identify the exact unresolved item; do not imply verification. |
| Candidate artwork or teaching diagram | Keep review status and technical findings in the review edition, not as repeated reader-facing prose. |

Consolidation must not remove a warning that changes a reader's decision, conceal unresolved
toxicity or invasive-status questions, or make a provisional date appear authoritative.

### 3.3 Structure, transitions, and repetition

Organize instructional content as a progression from understanding the site, to building and
maintaining growing conditions, to establishing plants, managing the garden, and harvesting
and renewal. Use the proposed five-part structure as a design hypothesis, not a requirement to
move text before a complete content map is reviewed:

1. Understanding the garden.
2. Building the growing environment.
3. Growing and establishing plants.
4. Maintaining and diagnosing the garden.
5. Harvesting, propagation, and renewal.

Make each chapter state its reader task, build on prior concepts, and point to relevant plant,
calendar, figure, or evidence references. Consolidate repeated explanations where appropriate;
where repetition helps reference use, make the second appearance serve a distinct purpose
(principle, procedure, or diagnosis) and cross-reference the fuller treatment.

Use a garden-rule callout only when it expresses a memorable, consequential principle. Avoid
near-duplicate rules and unnecessary interruptions; target no more than one per major chapter.

## 4. Botanical and horticultural content standard

Treat taxonomy, morphology, ecology, cultivation, regional suitability, and gardening advice as
separate claim domains. A correct accepted name does not verify a care instruction, and a
plausible care instruction does not verify species identity.

### 4.1 Plant profile content model

Use one consistent, searchable framework while writing species-sensitive prose. Assess each
field for every profile; do not fill fields with guesses or force irrelevant sections into every
entry.

| Field | Editorial requirement |
|---|---|
| Identification | Accepted scientific name and authority, supported synonyms, and common-name scope. |
| Classification | Accepted family and taxonomic concept; retain genuine authority disagreements. |
| Life history | Botanical life cycle distinct from typical horticultural production (for example, biennial botanically, grown as an annual crop). |
| Morphology | Evidence-supported habit, roots or storage structures, stems, leaves, flowers, fruits, seeds, and diagnostic distinctions as relevant. |
| Distribution and habitat | Native range and introduced/naturalized status kept distinct; source scope and geographic limits stated. |
| Phenology | Supported growth, flowering, fruiting, dormancy, and seasonal variation. |
| Cultivation | Soil, moisture, light, temperature, spacing, planting, maintenance, pruning, and harvest only where relevant and supported. |
| Propagation | Method-specific structures and conditions; distinguish roots, rhizomes, bulbs, corms, and stem or root tubers accurately. |
| Problems and safety | Supported pest, disease, toxicity, invasive, and ecological claims with appropriate safety escalation. |
| Local considerations | Errington-specific advice only where local evidence warrants it; otherwise state what site conditions the reader should observe. |
| Evidence and status | Claim-level sources, assessment state, unresolved fields, and review provenance in the technical apparatus. |

Use a concise reader-facing narrative plus a compact identification panel where the design
supports it. Keep stable IDs, raw registry values, source excerpts, and workflow status
available for traceability without making every entry read like a database export.
Profile length and botanical depth should reflect the plant and reader need, not a fixed word
count. Do not invent characteristic prose to make entries appear distinctive.

### 4.2 Terminology and names

Create and maintain a controlled terminology list covering botanical ranks, life-cycle terms,
plant organs, propagation, phenology, soil and climate vocabulary, and evidence-state labels.
Record preferred term, definition, permitted variants, scope, source or policy basis, and
affected record IDs. Audit existing usage before changing it.

Explicitly distinguish botanical life cycle from cultivation practice. Audit bulb, corm,
rhizome, tuber, root, stolon, runner, fruit, seed, and related organ terms against each exact
taxon and claim source. Use italics for genus and species names and preserve correct rank,
authority, cultivar, hybrid, and group formatting. Common names alone do not establish an
unambiguous taxon. Preserve competing taxonomic concepts as conflicts until resolved by
qualified review.

### 4.3 Local climate and ecology

Apply the existing climate policy consistently. Keep Canadian Plant Hardiness Zone, USDA zone,
BEC classification, observed frost events, frost-date statistics, and garden microclimate
distinct. The regional 8a baseline and April 15 / October 15 planning anchors remain provisional
unless authoritative evidence and policy decisions change them. Do not infer garden-specific
planting dates from station data alone.

Address maritime exposure, summer moisture, winter saturation, drainage, cold-air pooling,
elevation, woodland/open-site differences, native and introduced plants, invasive risks, and
pollinator habitat only to the level supported by traceable regional evidence. Make limitations
useful to a gardener rather than repeating generic disclaimers.

## 5. Five-volume integration

Each volume must have a defined reader purpose and a clear relationship to the others.

| Volume | Editorial role | Integration requirement |
|---|---|---|
| I — Core handbook | Progressive instruction from site observation through garden renewal. | Explain concepts once; cross-reference the relevant plant, month, figure, or deeper procedure. |
| II — Monthly calendar | A year-long guide to seasonal observation and supported tasks. | Separate original source record from interpretation and independently supported advice. |
| III — Plant directory | Searchable, species-sensitive botanical and horticultural reference. | Stable IDs, name indexes, evidence status, relevant calendar links, and related figures. |
| IV — Botanical atlas | Approved scientific plates for the reader edition. | Include only identity-verified, anatomically supported, rights-cleared artwork; pending candidates stay in review materials. |
| V — Educational figures | Reviewed diagrams that teach defined concepts. | Organize into learning sequences, state objectives and captions, and link each figure to relevant instruction. |

The opening pages must identify the work as an encyclopedia and guide the reader without
repeating the same qualifications in navigation, editorial notes, and every volume. Front
matter must distinguish reader guidance from technical review apparatus.

### 5.1 Calendar

Keep the historical transcription immutable unless a documented, source-backed correction is
approved. Present it separately from reader-facing guidance. Preserve original grouping,
symbols, category, page, and wording; never silently split a grouped source row into individual
recommendations. Any normalized interpretation must identify its basis and remain distinct
from independent horticultural verification and Errington applicability.

Write monthly introductions as a connected seasonal progression, while treating each month as
independently findable reference material. Explain the decision conditions behind an action,
not simply repeat a task list. Verify transcription/layout discrepancies against the source
page image, not only its PDF text layer. Unsupported or ambiguous timing stays withheld or
clearly unresolved.

### 5.2 Illustrations and figures

Separate the reader edition from the technical review edition. Candidate artwork, review
queues, unresolved identity, and rights findings belong in review artifacts; they are not
substitutes for approved reader-facing plates.

For each plate, require identity, anatomy, evidence, provenance, creator, license/permission,
print dimensions, and rights gates applicable to the asset. Aesthetic consistency does not
prove botanical accuracy. Preserve the pre-owned-book theme, with varied handwritten notes
and inks only where rights, source, and design policies permit; do not imply historical
annotation or invent handwriting provenance.

For each educational figure, record the learning objective, source-backed labels and
relationships, units where relevant, caption, alt text, linked chapter, and review state.
Remove repeated titles in captions while retaining unique figure IDs. Do not auto-correct
scientific content without direct evidence; deterministic numbering and broken-reference
corrections require before/after records and validation.

## 6. Publication design and accessibility

Use the shared publication design system rather than introducing a competing visual language.
Retain the established book dimensions, restrained natural palette, readable typography, and
mandatory pre-owned-book motif. Apply a consistent hierarchy to volume and chapter titles,
body text, botanical names, metadata, captions, tables, page furniture, and source references.
Handwritten display type is a selective accent, never a body-text substitute.

Maintain reusable templates for volume and chapter openings, ordinary text, profiles,
calendar entries, plates, tables, figures, references, and appendices. Templates may differ by
content purpose but should share typography, margins, grid, navigation, and caption logic.
Keep captions with their artwork, preserve adequate contrast and print-scale legibility, and
avoid both cramped pages and decorative whitespace that strands short passages.

Review page density, orphaned headings, clipping, overlap, widows/orphans, inconsistent
folios, broken references, tables, image quality, and anomalous blank pages. Provide meaningful
reading order, searchable text where possible, descriptive alt text, and non-colour-only
status cues. Record accessibility checks separately from visual and scientific review.

Do not redesign solely to imitate external publications or reuse their protected content.
Style references guide broad art direction only; all borrowed assets require their own
documented provenance and rights.

## 7. Editorial change register

Every substantive editorial revision must produce a machine-readable and human-readable
change register for the exact source and publication build. Prefer extending an existing
appropriate register; do not overwrite historical review records.

Each change record should include:

- Stable change ID and change-set ID.
- Source file, stable record ID where applicable, volume, chapter, and old/new page map.
- Before and after text or a precise redacted-safe diff reference.
- Change type: retained, rewritten, moved, consolidated, removed, terminology, factual
  correction, layout, or cross-reference.
- Reason and reader benefit.
- Evidence IDs and source locators for factual changes; `NOT_APPLICABLE` with rationale for
  purely stylistic changes.
- Risk class and affected botanical, safety, climate, calendar, artwork, rights, or policy gate.
- Automated checks run and outcomes.
- Named editorial reviewer and date for editorial acceptance; named qualified scientific
  reviewer and date where a scientific decision is required.
- Disposition, unresolved issue, and whether it blocks reader publication.

Never record an automated suggestion as a completed human review. Keep correction proposals
and accepted changes distinguishable. Use stable locators or quoted anchors alongside page
numbers because pagination changes during rebuilds.

## 8. Required audits and review sequence

Complete the work in controlled, reviewable increments. Do not rewrite the entire manuscript in
one generated pass.

### Stage A — Baseline and content map

- Record exact source commit, handbook and component hashes, page counts, source hashes, build
  environment, and current release status.
- Inventory all chapters, sections, plant records, calendar layers, figures, illustrations,
  references, templates, and status callouts.
- Map duplicate/overlapping explanations and existing cross-volume links.
- Verify every reviewer's page-specific finding against the current PDF.
- Mark facts and proposals as **verified**, **accepted for implementation**, **rejected with
  reason**, or **needs human decision**. Do not silently promote an audit opinion.

### Stage B — Editorial architecture and controlled language

- Publish the approved voice, terminology, capitalization, citation, qualification, caption,
  cross-reference, and status-label standards.
- Define the roles and intended audiences of all five volumes and front matter.
- Decide which content is reader-facing, technical evidence, or review-only.
- Add regression examples for strong passages and for identified repeated or awkward patterns.

### Stage C — Evidence and terminology reconciliation

- Audit scientific names, authorities, families, synonyms, ranks, life cycles, morphology,
  storage organs, native/introduced status, safety, and ecological claims.
- Create claim-to-source links and record disagreements, source scope, and unresolved fields.
- Apply terminology changes only after checking their scientific meaning and every affected
  record.
- Escalate taxonomic, safety, invasive-status, and local-climate decisions to appropriately
  qualified human review.

### Stage D — Prose and structure

- Revise chapters and profiles in small, traceable batches using the approved standard.
- Improve transitions and cross-volume navigation; consolidate duplicated explanations where
  safe.
- Separate structured metadata from reader-facing narrative without deleting traceability.
- Review every batch for accuracy, meaning drift, unsupported claims, and changed uncertainty.

### Stage E — Calendar, figure, and art integration

- Separate source transcription from editorial and verified advice.
- Organize educational figures into coherent sequences with tested references.
- Keep candidate plates out of the reader edition until the existing evidence, rights, and
  artwork gates pass.
- Maintain a separate hash-bound review edition for unresolved candidates and technical notes.

### Stage F — Design, accessibility, and proof

- Apply shared templates, then build all component PDFs and the combined handbook.
- Run structural, source-integrity, typography, navigation, accessibility, and automated
  anomaly checks.
- Render all 1,010 pages at the resolution required by the existing print QA policy, binding
  every page report to PDF and preview hashes.
- Human editorially proof every page of the final edition. Targeted scientific, art, rights,
  and accessibility review must cover all flagged/high-risk material. A sample is not a
  substitute for the specified full proof.
- Record findings, corrections, reinspection, and reviewer identity/date. Keep AI-only and
  deterministic screening separate from human inspection.

### Stage G — Release decision

- Rebuild from source and verify the tracked handbook and all component PDFs are current.
- Confirm protected source checksums, page maps, bookmarks, references, indexes, captions,
  alt text, rights, and review records.
- Produce a change register, unresolved-blocker report, and final editorial/scientific/
  visual/rights/accessibility decision.
- Keep `NOT_READY` if any mandatory claim, identity, safety, rights, artwork, layout, review,
  or exact-commit CI gate is missing or fails.

## 9. Automated checks and human accountability

Automation may find repeated passages, inconsistent terminology, missing cross-references,
caption duplication, bad numbering, broken links, empty fields, layout anomalies, and
unresolved review states. It may propose edits and perform deterministic formatting or
reference repairs when the before/after state is preserved and affected tests pass.

Automation and AI must not:

- Certify literary quality, a coherent authorial voice, botanical identity, scientific
  correctness, or local suitability from text similarity or a confidence score.
- Treat a source URL, search snippet, or another generated passage as claim support.
- Infer rights from absent copyright information.
- Turn candidate artwork or figures into approved assets.
- Claim human page inspection, editorial review, or publication approval.
- Remove qualified uncertainty merely to improve readability.

Human review must be attributable to a named reviewer, date, exact source/build hash, scope,
decision, and rationale. Scientific review requires suitable expertise for the issue. If the
repository lacks such a reviewer, leave the issue explicitly unresolved and publication
withheld; do not fabricate one.

## 10. Acceptance criteria

The edition is not complete until all applicable criteria are evidenced for the same final
source commit and PDF hashes.

| Gate | Acceptance evidence |
|---|---|
| Editorial identity | Approved publication architecture, style guide, volume roles, and consistent reader-facing status language. |
| Prose and continuity | Every chapter/profile mapped and edited or explicitly retained with rationale; all substantive edits in the change register; named human editorial sign-off. |
| Repetition | Duplicate report reviewed; each consequential repeat is removed, cross-referenced, or justified for independent reference use. |
| Botanical content | Claim-level evidence, accepted-name basis, precise terminology, and required qualified decisions; unresolved high-risk claims withheld. |
| Calendar | Original transcription preserved; corrections and source-image discrepancies reviewed; no historical row represented as independent confirmation. |
| Illustrations | Each reader-facing asset passes identity, anatomy, rights, evidence, visual, and print gates for its exact hash; otherwise withheld. |
| Educational figures | Objectives, labels, captions, sources, alt text, references, and required human scientific review are complete. |
| Design and accessibility | Shared template conformance plus documented type, contrast, reading order, link, text extraction, and alt-text checks. |
| Page proof | All pages in the final 1,010-page build have valid hash-bound renders and attributed human editorial proof; findings are resolved and reinspected. |
| Publication integrity | Handbook and component PDFs rebuild cleanly, are current in the commit, and pass structural/navigation/source validation. |
| Accountability | Change register, unresolved queue, named review decisions, exact build hashes, and exact-commit required CI are complete. |

No aggregate score overrides a failed mandatory gate. The submitted editorial scorecard may be
retained as reviewer opinion but is not a release metric unless a named human re-assesses the
defined criteria against the final edition.

## 11. Implementation reporting

Each implementation increment must report:

- Commit and exact handbook/component hashes reviewed.
- Source files and sections changed, with change-register IDs.
- Changes retained, rewritten, moved, consolidated, removed, or deferred.
- Scientific evidence and human decisions added; do not conflate these with editorial edits.
- Tests, structural checks, and page renders actually completed.
- Number of pages machine-screened and number human-proofed, reported separately.
- Remaining blockers by record/page, expertise needed, and publication impact.
- CI run IDs and outcomes for the exact commit.

Never describe a specification, generated report, populated template, candidate, OCR result,
or successful build as completed editorial redevelopment or publication readiness.
