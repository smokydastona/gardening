# Publication design system

Status: shared design tokens, topic-color accents, supporting-volume front matter, plant indexes, source-calendar cross-references, post-pagination profile page maps, and reader-edition quick navigation are implemented. The publication remains `NOT_READY`.

The shared voice, terminology, five-volume editorial roles, change-register requirements,
and human review acceptance gates are specified in
[EDITORIAL_IMPLEMENTATION_SPEC.md](EDITORIAL_IMPLEMENTATION_SPEC.md). That specification
does not represent completed editorial review or approval.

## Page standard
All five volumes and the combined handbook use one portrait book page, 6.125 × 9.25 in (the existing encyclopedia
format), margins 0.62 in sides and 0.72 in top/bottom. Landscape is no longer used; the monthly guide was the only
landscape exception and its content fits portrait. Tokens live in `src/gardening/publishing/design.py`.

## Typography
Body 10.5 pt, table and caption text 9 pt minimum. Parchment background, ink/green palette and Times body with the
ReenieBeanie display face are retained.

`design.normalize_layout_text` normalizes presentation whitespace and line endings while preserving word order,
punctuation, paragraph breaks, and Markdown list indentation. Source CSVs and manuscripts are not rewritten by the
PDF layout layer. ReportLab paragraphs and table-cell paragraphs wrap within their assigned content widths.

Chapter headings use a restrained topic palette for climate, soil, vegetables, flowers, fruit, native plants, and
pollinator topics. The monthly guide adds a twelve-month color ribbon with the current month highlighted. These colors
are navigational cues, not verification or category claims.

## Templates and Volume I
Volumes II–V use the shared cover, title, and publication-information flowables from `design.add_volume_front_matter`.
These pages identify the documents as working review editions and do not invent copyright ownership, publication dates,
or asset permissions. Volume I now consumes the shared page size, margins, colours, body/table/caption sizes, and
whitespace normalizer; its existing cover treatment and pre-owned-book notes remain in place.

## Navigation (implemented)
Each supporting volume has running headers, page numbers, and PDF bookmarks. Plant directory profiles include up to
three matching source-calendar rows, with month, source section and page, while explicitly labeling the timing as an
unverified transcription and flagging grouped rows. The plant directory includes clickable
common-name and recorded scientific-name indexes for all registry rows, plus a category index labelled as registry
grouping rather than topical coverage. Every index points to a stable plant-record bookmark. Taxonomy status remains
visible and names are not silently corrected.

Each supporting-volume build writes a post-pagination JSON page map to
`reports/publication_page_maps/`. The map records bookmark titles and final one-based page numbers. The combined
handbook has a linked contents page, a task-oriented quick-reference page, and imports the component outlines.
Navigation links target the actual volume starts; component pagination remains independent and the reader edition
retains all component pages.

## Quality reporting
`validate_pipeline.py --publication` validates PDF structure, required navigation, bookmark destinations, and internal
link destinations, then writes `reports/PUBLICATION_QA.json` and `reports/PUBLICATION_QA.md`. The report explicitly
does not claim botanical approval, print quality, or a human page-by-page visual review. Every generated volume and the
combined handbook must still receive expert editorial and visual review before publication.

For the current in-progress build, all six PDFs (1,039 pages total) were rendered at 144 dpi under
`build/redesign_review/pages/`. `reports/PAGE_VISUAL_QA.json` records rendering and inspection separately, and does not
mark any page as visually verified. An earlier overview scan applied to the previous build only. A complete print-size
human review is still required.

The combined edition starts with the illustrated encyclopedia cover, then contents and quick reference. The source
cover is not duplicated inside Volume I. Its contents lists physical PDF page numbers; component folios continue to use
their original local physical page numbers, restarting in each volume. Supporting-volume covers omit their folios,
while interior folios include the cover in the count.

## Calendar (implemented)
Source rows are untouched (359). Each printed row shows source category and source page, source wording, and the
editorial action label, labelled as editorial. Source pictograms are printed as bracketed labels from the source's own
legend (`calendar_symbols.py`) because no emoji font is bundled; a legend is printed. Both Snowdrop rows remain with
their distinct categories. Climate wording: Zone 8a is a provisional baseline; dates are approximate anchors.

## Remaining limitations
The category index reflects the registry's categories and is not a comprehensive subject index of all handbook
chapters. Cross-volume links currently provide navigation to volumes, not every plant-specific calendar occurrence.
Automated validation checks structural link destinations but does not detect every visual collision or clipping case.
The current reports do not constitute human inspection of every rendered page. Publication readiness stays
`NOT_READY` while botanical, calendar, illustration, educational-figure, and editorial approvals remain open.
