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
| Entries human-reviewed | 0 |
| Entries independently verified | 0 |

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
3. Independently verified recommendation: `NOT_VERIFIED` for every entry.
4. Errington-specific recommendation: `NOT_ESTABLISHED` for every entry.

## Open source ambiguities

- The legend uses 🌍 for indoor sowing and inside the transplant pair 🌍→🌍, so a lone 🌍 is ambiguous.
- Zone 8a (calendar PDF) versus 8b (both chart images) and the April 15 / October 15 frost anchors are
  unresolved; see `docs/CLIMATE_EVIDENCE.md`.
- Symbol-column mismatches may be transcription column-parsing errors or genuine source layout; each needs a check
  against the source page image.
