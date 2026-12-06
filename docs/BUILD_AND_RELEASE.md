# Build and release

## Reproducible build

Create the locked Python environment and run:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock.txt
.venv/bin/python build_all.py
.venv/bin/python generate_release_status.py
```

`build_all.py` validates source counts, rebuilds calendar and registry outputs, regenerates the
five component PDFs under `publications/components/`, assembles
`Errington_Complete_Gardening_Handbook.pdf` at the repository root with one master
contents page and section bookmarks, and validates all six generated PDFs. The complete reader
edition is the sole all-in-one publication deliverable; component PDFs remain build and QA
inputs. It also generates `publications/review/Errington_Educational_Figure_Review.pdf` as a separate review
artifact; that candidate packet is not included in the reader edition or the five-volume
publication set. The build fails on source, build, or publication validation errors.
It also verifies the committed research archive index and each archived object's SHA-256
without network access; missing, changed, or unindexed archive objects fail validation.
See [permanent research archive](RESEARCH_LIBRARY.md#permanent-research-archive).
The repository-wide editorial redevelopment requirements and release acceptance criteria are
defined in [EDITORIAL_IMPLEMENTATION_SPEC.md](EDITORIAL_IMPLEMENTATION_SPEC.md). The
specification is not evidence that editorial, scientific, artwork, rights, accessibility, or
page-proof gates have passed.

## Required handbook freshness

Every change proposed for `main` must include the current
`Errington_Complete_Gardening_Handbook.pdf` and its five component PDFs. Before committing,
run `gardening build all` and include any changed PDFs in the same commit. A rebuild whose
contents have not changed may produce identical bytes; do not change the PDF merely to record
a new commit.

The **Handbook freshness** job in **Build Encyclopedia** rebuilds from source for every push
to `main`, pull request targeting `main`, and merge-group check. It fails if the tracked
handbook or any component is missing, empty, or differs from the rebuild. The separate
**Auto-rebuild deliverables** workflow is a post-push fallback: it publishes only the six PDFs
and refuses to push if `main` advanced while rebuilding. It cannot retroactively make a stale
commit current or guarantee execution when Actions is blocked.

For this check to be a hard merge requirement, a repository administrator must enable Actions
and require the **Handbook freshness** status check on `main`, with direct and force pushes
restricted and checks required to be current. A failed, missing, or `action_required` run is
not a pass. Local Git commits and branch protection bypasses cannot be enforced by a workflow.
This freshness gate does not grant scientific, artwork, rights, or publication approval.

`generate_release_status.py` validates source checksums and the authoritative registry,
reconciles all historical master-plan entries against the retained registry, checks asset
hashes and approval states, and reports the current PDF files and page counts. It writes
`reports/CURRENT_RELEASE_STATUS.md` and `reports/PLANT_SCOPE_RECONCILIATION.csv`. It does
not run tests or CI and does not infer scientific verification or human approval.
`reports/REPOSITORY_INVENTORY.json` is the hash-bound machine-readable inventory used by the
release-status, verification, publication-QA, project-status, and page-visual-QA reports.
The build also writes `reports/BUILD_STATUS.json`,
`docs/project/PROJECT_STATUS.md`, and
`publications/manifests/PUBLICATION_REGISTER.json`; the latter two are generated from the
inventory and review evidence without inferring approval. Regenerate the inventory directly
with `.venv/bin/python -m gardening.reporting.repository_inventory`.
`gardening verify dashboard` writes `reports/AUTOMATION_DASHBOARD.json` and
`reports/AUTOMATION_DASHBOARD.md`, and is included in `gardening reports generate`. It reports
hash-bound subsystem coverage and record-level review queues without changing evidence or
approval states. PDF review records identify individual document pages; valid renders, AI
screens, and human inspections remain separate measures.
`gardening reports generate` refreshes the PDF inventory and publication QA before generating
dependent status reports. The dashboard compares the inventory ID and source commit across the
generated report set and exits nonzero when a report is missing, malformed, or tied to a
different snapshot.
The generated `reports/IMPLEMENTATION_BASELINE_CURRENT.md` is a human-readable snapshot from
that inventory; the older implementation baseline retains its historical commit context.
The inventory's `repository.commit_sha` identifies the source snapshot used to create its
records, not the later Git commit that contains the generated inventory itself. That commit
is the release-attestation commit. This one-way provenance avoids a self-referential
inventory/commit cycle; verify both commits from Git history when preparing a release.
For a commit-matched local snapshot without modifying tracked reports, first validate sources
and then build an inventory directly from a clean checkout:

```sh
gardening validate
mkdir -p build
python -c 'import json; from pathlib import Path; from gardening.reporting.repository_inventory import build_inventory; i = build_inventory(Path.cwd()); assert not i["repository"]["worktree_dirty"], "worktree must be clean"; Path("build/commit-inventory.json").write_text(json.dumps(i, indent=2, sort_keys=True) + "\n")'
```

The ignored `build/commit-inventory.json` identifies the checked-out commit and the actual
locally available evidence; it does not attest to CI, approval, or evidence absent from the checkout.

`gardening calendar review-audit` creates the per-entry evidence register at
`reports/calendar_audit/CALENDAR_REVIEW_REGISTER.csv` only if it does not exist, then
validates it without overwriting review decisions. Source changes or incomplete records
must be reconciled in the existing register. Its `--require-ready` option fails until
every recommendation has source-backed review and publication approval.
`gardening calendar source-text-audit` compares each of the 359 transcribed rows with
the source PDF text layer and writes a PDF-hash-bound result to
`reports/calendar_audit/CALENDAR_SOURCE_TEXT_CHECK.csv`. This check can identify transcription
differences but cannot verify table layout, gardening claims, or local applicability; it does not
change the review or publication status of any recommendation. Preliminary image findings for the
three discrepant source rows are separately recorded in
`reports/calendar_audit/CALENDAR_SOURCE_PAGE_FINDINGS.csv`; they identify transcription/layout
follow-up only and are not horticultural review or publication approval.
`gardening audit-visual-qa` refreshes `reports/PAGE_VISUAL_QA.json` against the current PDF
hashes and page counts for every tracked PDF, including legacy/source PDFs and internal
review artifacts. It fails if a tracked PDF has no explicit inventory role and records all
pages as unverified until they have readable print-scale renders and human page-by-page
review; render records require an existing preview, matching SHA-256, recorded pixel
dimensions, and at least 300-DPI dimensions. Missing or changed previews invalidate the
render claim; `--require-ready` enforces the review gate.
`gardening render-visual-qa` produces 300-DPI JPEG previews for every inventoried page under
ignored `build/pdf_qa/`. Rendering does not mark a page inspected or approved; a reviewer must
visually inspect the exact rendered page and record hash-bound findings.
Existing valid previews at the requested resolution or higher are reused. If a reviewed preview
is missing, invalid, or below the requested resolution, rendering stops rather than replacing it;
reconcile its recorded review evidence before generating a replacement.
New previews are ignored build artifacts, although some earlier previews are tracked. A fresh
checkout must regenerate missing previews before its inventory can validate their recorded hashes.
The supplemental `reports/AI_PAGE_VISUAL_INSPECTION.csv` records the AI-only anomaly screen.
The repository inventory counts an AI screen only when its PDF and preview hashes match the
current page, its reviewer/date/status are valid, and its publication approval remains
`NOT_APPROVED`. AI-screened pages remain separate from human-inspected and approved page
counts; this mechanical screen does not replace print-scale human inspection.
For older screen records containing only a PDF basename, the inventory accepts the basename
only when it uniquely identifies an inventoried publication. A second record for that page,
an ambiguous basename, or a stale PDF or preview hash still invalidates the screen. The
original records are retained unchanged; missing local previews must be regenerated to
their exact recorded hashes before they can count.

After committing all changes and waiting for GitHub Actions to finish on that exact `main`
commit, run `gardening audit-hosted-ci --require-ready`. It checks the current commit's CPU
CI, Build Encyclopedia, and Auto-rebuild deliverables runs and requires a completed successful
conclusion with at least one successful job in each. Missing runs, failed jobs, zero-job
`action_required` runs, stale commits, and a dirty worktree do not pass. Its local
`build/hosted_ci/HOSTED_CI_STATUS.json` output is ignored because a CI record cannot remain
current after another commit. The older tracked `reports/HOSTED_CI_STATUS.json` is a
historical snapshot and is not used as current evidence. CPU CI runs on pushes to `main` as
well as pull requests.

## Reader-facing deliverable

- `Errington_Complete_Gardening_Handbook.pdf` combines all five validated components, preserves
  their pages and internal navigation, and adds a linked master contents page and PDF bookmarks.

The five source PDFs remain generated and structurally validated as component build outputs
under `publications/components/`: `Errington_Gardening_Encyclopedia.pdf`,
`Errington_Monthly_Gardening_Guide.pdf`, `Errington_Illustrated_Plant_Directory.pdf`,
`Errington_Botanical_Illustration_Collection.pdf`, and
`Errington_Educational_Figure_Collection.pdf`.

Generated Markdown, CSV, reports, and PDFs are outputs. Source PDFs and chart images, the
plant registry, the calendar transcription, botanical evidence, claims, and release records
remain source or evidence inputs.

`ERRINGTON_GROWER_HANDBOOK.md` is editorial source included in the encyclopedia. Its profile
template and worksheets do not supply verified plant-specific values. The listed external
source summaries require direct source and claim review before publication.

## Release gating

The project is release-gated by independent statuses:

- Software implementation
- Data integrity
- Botanical verification
- Horticultural verification
- Local climate verification
- Calendar verification
- Illustration approval
- Publication layout
- Reproducible build
- CI validation

Passing tests or generating PDFs does not change unresolved botanical or climate statuses to
verified.

## Mandatory illustration art-direction gate

Every illustration must meet the [mandatory art-direction standard](ILLUSTRATION_ART_DIRECTION.md)
and pass the repository's hash-bound human review and rights-approval workflow before appearing
in a reader-facing publication. Review the exact candidate against cited evidence, including
identity, anatomy, labels, composition, print-scale quality, provenance, and rights. Automated
checks, prompts, and style configuration do not establish artistic quality or scientific
accuracy. Failed, incomplete, or stale review blocks illustration approval and publication.

## Mandatory encyclopedia design gate

Every edition of the encyclopedia must retain the pre-owned-book theme: aged-paper styling
and readable editorial handwritten-style notes and additions distributed throughout the
volume, using multiple distinct handwriting fonts and pen-ink colors. These are designed
editorial notes, not claims that real previous owners wrote them or independent evidence.
Keep source warnings and body text legible; never use the theme to imply a claim was verified.

`validate_pipeline.py --publication` blocks the publication build if the encyclopedia has
too few notes or too few annotated pages (at least one note per ten pages and one annotated
page per twenty pages, with minimums of five notes and three pages), does not spread notes
near both ends, lacks five different note texts, or does not render them at 10 points or
larger in all three embedded handwriting fonts and at least three ink colors. This is a
minimum structural gate, not a judgment of appearance, legibility, or print accessibility.
Before any release, a human must review the complete PDF at print size and confirm the
pre-owned visual theme, varied handwriting and inks, contrast, readability, and absence of
overlaps or clipping. Failed or incomplete automated or human review blocks release; do not
silently disable or weaken this gate in future versions.

## Keeping the primary deliverable current

`Errington_Complete_Gardening_Handbook.pdf` is the main deliverable and must be rebuilt and committed whenever any
manuscript, data, figure or illustration input changes: run `gardening build all`, then commit the handbook and the
component PDFs. Two independent checks enforce this:

* `build-encyclopedia.yml` rebuilds on every push and pull request to `main` and fails if the committed handbook differs.
* `tests/integration/test_combined_pdf.py::test_committed_handbook_matches_committed_components` fails when the handbook's
  pages differ from the committed component PDFs. Component PDFs carry build timestamps, so only the handbook is
  byte-reproducible; do not commit timestamp-only changes to the components.

Being current is not the same as being publication-ready: the release decision is separate (`reports/CURRENT_RELEASE_STATUS.md`).

## Claim-level plant verification

Source-attributed practical growing profiles are stored separately in
`data/practical_plant_profiles.json` and appear in the plant field index and directory.
They are editorial guidance, not claim verification or property-specific observations.
The current profiles were drafted using search-result excerpts of the linked horticultural
sources; the full guides could not be retrieved. AI-researched means drafted with cited
sources. AI-reviewed additionally records an AI consistency and support check with
`ai_review_date`; this is not a human expert sign-off. Owner-reviewed requires
`owner_reviewer`, `owner_review_date`, and an `owner_attestation` that the owner checked
the sources and accepted the profile. The attestation must read `I checked the cited
sources and accept this profile.` Do not infer owner acceptance from a user request.
Profiles without practical content remain explicitly pending.

Verification is tracked per claim, not per plant. `claims/CLAIM_SOURCES.csv` holds each claim with its source, access date,
exact supporting passage, reviewer and status; `claims/CLAIM_CATEGORIES.csv` assigns each claim to one of seven categories
(accepted name and authority, synonyms and common names, BC native/introduced status, Errington regional suitability,
hardiness/exposure/soil/moisture, flowering/fruiting/propagation, toxicity/invasiveness/cautions).
`gardening verify claims` writes `reports/PLANT_CLAIM_MATRIX.csv` (also run by `gardening reports generate`).

- A claim is VERIFIED only with a supporting passage, source dates, a named reviewer and a review date; a source that merely mentions the plant does not qualify.
- Conflicting or contradicted claims are DISPUTED; anything else is UNRESOLVED. A category with no claims is UNRESOLVED.
- A plant is VERIFIED only when all seven categories are VERIFIED, so verified taxonomy never verifies regional growing advice.
- Never bulk-mark records; the 137 plant IDs and the 359 calendar entries are not changed by this layer.

### Pilot batch (taxonomy only)

The pilot covers plant-tomatoes (established crop), plant-arugula (name adjudication), plant-camas (BC native, toxic lookalike),
plant-buddleja (introduced, invasiveness) and plant-sweet-pea (toxic seeds, name ambiguity). Only the `accepted_name_and_authority`
category has source-transcribed claims so far, retrieved through the research-relay workflow, which preserves each response body,
URL, timestamp, HTTP status and SHA-256 under `research_evidence/relay/<request_id>/`. Claims cite the relay request and body number
in `source_version`, and a test re-hashes the body against `source_sha256`. Taxonomic disagreements are recorded as positions in
`claims/TAXON_ADJUDICATIONS.csv`; they stay `pending-human-review` and automated retrieval can never record a decision.
`reports/CLAIM_CATEGORY_REPORT.csv` shows claim-level and plant-level outcomes by category.
