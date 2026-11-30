# Calendar audit (mechanical layer)

Status: `IN_PROGRESS`. This is not a horticultural review. The verbatim transcription in
`errington_calendar_entries.csv` is unchanged and `SOURCE_SHA256SUMS.txt` still covers it.

| Measure | Value |
|---|---:|
| Entries audited | 359 |
| Months | 12 |
| Grouped source rows | 158 |
| Individual members listed from grouped rows | 462 |
| Members with no registry match | 169 |
| Entries with at least one flag | 180 |
| Entries human-reviewed by this mechanical audit | 0 |
| Entries independently verified by this mechanical audit | 0 |

## Flags (candidates for human review, not corrections)

| Flag | Count |
|---|---:|
| grouped-row | 158 |
| no-column-content | 8 |
| same-name-in-multiple-sections | 6 |
| symbol-column-mismatch | 20 |

## Layers

1. Verbatim transcription: unchanged.
2. Symbols decoded with the source calendar's own legend; grouped rows split into members. A member is not an
   individual recommendation.
3. This mechanical audit does not determine independently verified recommendations.
4. This mechanical audit does not establish Errington-specific recommendations.

The per-entry evidence and decision fields are in `CALENDAR_REVIEW_REGISTER.csv`. Missing source review,
unresolved plant identity, unsupported claims, and incomplete reviewer states remain explicit; they are not
treated as passed checks. This file is created only when absent and is not reset when the audit is rerun.

## Open source ambiguities

- The legend uses 🌍 for indoor sowing and inside the transplant pair 🌍→🌍, so a lone 🌍 is ambiguous.
- The original calendar and chart conflict on hardiness-zone labels, and its April 15 / October 15 frost anchors
  are not verified safe dates; see `docs/CLIMATE_EVIDENCE.md` and `docs/CLIMATE_PUBLICATION_DECISIONS.md`.
- Symbol-column mismatches may be transcription column-parsing errors or genuine source layout; each needs a check
  against the source page image.
