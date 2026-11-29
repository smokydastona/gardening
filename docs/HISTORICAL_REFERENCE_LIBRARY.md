# Historical reference library and catalogue

Three categories are kept apart: **botanical-evidence** (photographs that may support morphology,
still needing human review), **historical-style** (technique, composition, colour, paper) and
**decorative** (borders, typography). Style and decorative images are never evidence of anatomy.

## Acquisition (network runs in Actions)
* `acquire-historical-references.yml` – British Library public-domain engravings → *unverified* candidates.
* `gardening illustrations references acquire` – Wikimedia Commons photographs → review queue.
* A person confirms rights and subject, then runs
  `gardening illustrations references promote-historical ID --verified-by "Name"`.

## Catalogue (CPU only, offline)
```
gardening illustrations references catalogue
gardening illustrations references search "flora" --period 187 --min-width 1000 --verified no
gardening illustrations references export ID1 ID2 --out refs.zip [--include-unverified]
```
Output: `plant_illustrations/reports/reference_catalogue.html` (open locally: search, filters,
thumbnails, rights badge, original-source link) and `manifests/reference_catalogue.{json,csv}`.
Exports verify file hashes, include `provenance.json/csv`, and omit unverified items unless asked.
The catalogue is built from this repository's manifests and needs no third-party service.
Current content: 16 unverified British Library candidates; no verified records yet.

## Evidence audit
`botanical-evidence-audit.yml` (manual + weekly) runs `validate-evidence --check-links` and uploads
CSV/JSON/Markdown reports. A reachable link does not prove it supports the claim; nothing is
marked verified.

## AI-input rights status
Catalogue entries carry `ai_input_status`: `AI_INPUT_PERMITTED` (public domain/CC0 or person-verified),
`AI_INPUT_PROHIBITED` (NC/ND) or `AI_INPUT_PENDING_REVIEW` (everything else). CC BY and CC BY-SA
photographs stay pending until a person reviews each one individually; CC BY-SA additionally needs a
project decision on ShareAlike obligations. A permissive licence never makes a photograph botanical
evidence: identity and diagnostic features still need human verification.
