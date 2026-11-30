# Complete edition specification

Target: a five-volume "Grower's Bible" that is scientifically authoritative, practical,
visually unified, complete, and usable in the garden. The existing handbook is a reference
manuscript; this specification defines what remains. Nothing below relaxes
[SOURCE_POLICY.md](SOURCE_POLICY.md): every claim stays unverified until cited and reviewed.

## Physical edition

- Matte, cream, acid-free stock heavy enough to prevent ghosting; low glare.
- Sewn cloth hardcover that lies flat, reinforced spine, ribbon bookmark.
- Generous margins reserved for field notes (frost, cultivars, harvests, sketches).
- Body in Garamond/Baskerville/Caslon/Sabon-style serif; classic serif display headings;
  subtle field-journal script for notes.
- The pre-owned-book theme remains a hard gate ([PUBLICATION_DESIGN.md](PUBLICATION_DESIGN.md)).

## Volumes

| Volume | Title | Scope |
|---|---|---|
| I | Gardening Foundations | Plant biology, climate, soils, water, tools, design, planning, season extension, greenhouses, raised beds, containers, composting, pollinators |
| II | The Complete Grower's Handbook | Seed starting, propagation, hardening off, pruning, training, rotation, intercropping, fertilization, irrigation, harvest, storage, preservation |
| III | Plant Encyclopedia | Full profile for every plant, never abbreviated |
| IV | Plant Identification Atlas | Growth stages, seedlings, flowers, roots, seeds, diseases, deficiencies, pests |
| V | Monthly Garden Almanac | Month, week, and season schedules built on the local calendar |

Machine-readable form: `src/gardening/edition/spec.py`.

## Plant profile fields

Seven sections: Identity, Botany, Growing requirements, Propagation, Cultivation, Problems,
Harvest (see `PROFILE_SECTIONS`). `gardening edition coverage` writes
`reports/PROFILE_COVERAGE.csv`, counting per plant the fields with a recorded value. Recorded
values remain `unverified`; absent fields are gaps, never inferred.

## Photography and illustration

Per species, thirteen life-stage images are required (`PHOTO_STAGES`);
`reports/PHOTO_COVERAGE.csv` lists each as `missing` until an approved, hash-bound asset
exists. Targets: 150-250 educational figures (57 candidate concepts implemented; source and
human review remain pending) and 250-400 total
illustrations across botanical plates, educational figures, and field-journal examples.
Prompts: [ILLUSTRATION_STYLE_SCRIPT.md](ILLUSTRATION_STYLE_SCRIPT.md).

## Reference tables

Empty, header-only tables in `reference_tables/`: vegetable, flower, fruit, soil, and seed
viability. Rows need `claim_ids` pointing to `claims/CLAIM_SOURCES.csv`; the seed viability
table is still pending source evidence.

## Field journal

Printable, header-only sheets in `field_journal/`: bed map, yearly plan, sowing,
transplant, harvest, soil test, weather, pest, cultivar trial, perennial maintenance.

Regenerate with `gardening edition templates`.

## Publication gate

`gardening edition validate-publish` exits non-zero unless every plant has >=80% profile
coverage and verified taxonomy, cultivar, and illustration status; every claim has a URL,
access date, and citation location with no orphans; each plant has a plant-scoped claim; the
reference tables are non-empty; and every educational figure exists and is approved. Run it
before integration tests and PDF builds. It is expected to fail until the content phases
are complete.

## Verification standard

No recommendation such as "Plant tomatoes in May" is publishable unless it states why, the
source, conditions, climate, cultivar, and uncertainty, and separates local observation from
general horticulture.
