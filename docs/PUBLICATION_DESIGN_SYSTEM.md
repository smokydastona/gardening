# Publication design system

Status: first slice implemented. Release status remains `NOT_READY`.

## Page standard
All five volumes and the combined handbook use one portrait book page, 6.125 × 9.25 in (the existing encyclopedia
format), margins 0.62 in sides and 0.72 in top/bottom. Landscape is no longer used; the monthly guide was the only
landscape exception and its content fits portrait. Tokens live in `src/gardening/publishing/design.py`.

## Typography
Body 10.5 pt, table and caption text 9 pt minimum. Parchment background, ink/green palette and Times body with the
ReenieBeanie display face are retained.

## Navigation (implemented)
Each supporting volume has a running header, page numbers and PDF bookmarks (months, plant letter groups and plants,
illustration entries, figures). The combined handbook has a linked contents page and imports every volume's outline.
Pagination is independent per volume; the combined handbook is paginated as one document.

## Calendar (implemented)
Source rows are untouched (359). Each printed row shows source category and source page, source wording, and the
editorial action label, labelled as editorial. Source pictograms are printed as bracketed labels from the source's own
legend (`calendar_symbols.py`) because no emoji font is bundled; a legend is printed. Both Snowdrop rows remain with
their distinct categories. Climate wording: Zone 8a is a provisional baseline; dates are approximate anchors.

## Not yet implemented
Common-name, scientific-name and subject indexes with a post-pagination page map; cross-volume references; the
quick-reference section; the Volume I (encyclopedia) migration onto the shared tokens module; link/bookmark
validators and a PDF QA report; cover/title/copyright templates for Volumes II–V.
