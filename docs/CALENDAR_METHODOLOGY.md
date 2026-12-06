# Calendar methodology

`errington_calendar_entries.csv` preserves the original supplied calendar transcription,
including source page, month, section, plant text, and row text.

The project does not infer a planting date for an ambiguous grouped entry. Slash-separated,
comma-separated, and general grouped labels remain visible and receive individual review flags.
Mechanical keyword action labels in `calendar_actions.csv` are classifications, not human
horticultural verification.

## Preliminary transcription reconstruction

Run `gardening reconstruct-calendar-transcriptions` to create
`reports/calendar_audit/CALENDAR_RECONSTRUCTED_TRANSCRIPTIONS.csv`. It retains all source IDs and
original values alongside a separate reconstructed view. The four image-checked corrections in
`data/calendar_transcription_corrections.json` are bound to the source PDF hash, source page,
original row, and original values; stale or duplicate corrections stop the command. They are
preliminary AI image checks, not human sign-off or horticultural verification. The original source
CSV, reviewer register, and publication pipeline are unchanged.

Page 79 demonstrates why finding a row in extracted text does not prove that every table cell was
captured: `CAL-0319` had a matching text substring but omitted its dormancy cell, which was
incorrectly attached to `CAL-0320`. Both rows require independent horticultural assessment.
The existing grouped-member audit still uses the original transcription, not this preliminary view.

## Initial independent recommendation check

`CAL-0061` and `CAL-0074` each describe late-March outdoor pea sowing. Oregon State University
Extension's [Growing Your Own, EM 9027](https://extension.oregonstate.edu/catalog/pub/em-9027-growing-your-own)
(revised August 2022, reviewed 2023), page 9, lists pea planting in January–August on the
Oregon coast and February–May in western Oregon valleys. The
[PDF](https://extension.oregonstate.edu/sites/extd8/files/documents/57811/growing-your-ownedr2small.pdf)
inspected on 2026-12-06 had SHA-256
`a99e12721cff54cffac59d81ebd25209002a9950e96217dfefadc4038b72789f`.
This is one independently consulted source for a different region, not evidence that the exact
weeks or local soil and frost conditions are established in Errington. Both recommendations remain
unresolved and withheld pending regional corroboration and review; no date has been recalculated.
