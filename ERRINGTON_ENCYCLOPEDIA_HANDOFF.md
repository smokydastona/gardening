# Errington Gardening Encyclopedia Handoff

> Historical handoff. Some verification, source-availability, and completion statements
> describe an earlier draft and are not current status. Use `SOURCE_AUDIT.md`,
> `docs/SOURCE_POLICY.md`, and `PLANT_VERIFICATION_REPORT.md` for current evidence.

## Project Goal

Create a print-ready, Errington-specific gardening encyclopedia for Errington, BC, focused on edible crops plus flowers and ornamentals, with per-plant growing guidance and per-plant hand-drawn botanical illustration briefs and prompts.

This file is intended as a complete handoff brief for another AI assistant so the project can continue without the original chat history.

## Source Hierarchy

Assign authority by subject rather than using one source to override every other source:

1. Errington timing: calendar text extraction plus checked-in crop and ornamental images. Preserve the Zone 8a text / Zone 8b image discrepancy.
2. Pollinator habitat and regional ecology: the 2017 Eastern Vancouver Island pollinator guide, labeled as ecoregion-wide.
3. Plant facts: the user-provided plant reference books, with exact edition and page citations verified for each claim.
4. General gardening practices: the Reader's Digest gardening PDF, not local timing.
5. If evidence is incomplete or conflicting, mark it pending instead of guessing.

## Local Workspace Artifacts

Relevant checked-in files:

1. [ERRINGTON_CALENDAR_FULL_TEXT.md](ERRINGTON_CALENDAR_FULL_TEXT.md), a text extraction whose original 89-page calendar PDF is not checked into this workspace.
2. [Planting Calander-Crops.png](Planting%20Calander-Crops.png)
3. [Planting Calander-Ornamentals.png](Planting%20Calander-Ornamentals.png)
4. [Vegetable_Gardening_Encyclopedia_With_Sp.pdf](publications/historical/Vegetable_Gardening_Encyclopedia_With_Sp.pdf), the supplied Reader's Digest reference PDF.
5. The session-provided `E.Vancouver.Isl.2017.ver6.pdf`, *Selecting Plants for Pollinators: Eastern Vancouver Island*; it is not checked into the repository.

The user also supplied three Internet Archive plant-reference books. Their source links and intended use are recorded in [ERRINGTON_GARDENING_ENCYCLOPEDIA_MANUSCRIPT.md](ERRINGTON_GARDENING_ENCYCLOPEDIA_MANUSCRIPT.md). Use them for attributed factual synthesis, not copied prose or illustrations.

The checked-in calendar extraction provides monthly text, while the chart images allow visual checks of the legend, plant lists, and the Zone 8b branding. The absent original calendar PDF prevents verifying the extraction against its page images.

## Verified From Local Images

### Climate Anchors

The checked-in chart images show:

1. Last expected frost date: April 15.
2. First expected frost date: October 15.
3. Both images are branded as Errington 8b calendars. The separate calendar text extraction says Zone 8a; retain both labels as an unresolved discrepancy.

### Edible Calendar Legend

From [Planting Calander-Crops.png](Planting%20Calander-Crops.png):

1. Red = Start seeds indoors.
2. Yellow = Transplant outdoors.
3. Teal/green = Direct sow / harvest.

### Ornamental Calendar Legend

From [Planting Calander-Ornamentals.png](Planting%20Calander-Ornamentals.png):

1. Red = Start seeds indoors.
2. Yellow = Transplant outdoors.
3. Green = Direct sow.
4. Blue = Bloom.
5. Gray = Dormant / divide.

## Visible Plant Scope From Local Images

### Edible Crops Visible On The Crop Calendar

1. Arugula
2. Asparagus
3. Beans
4. Beets
5. Bell Pepper
6. Broccoli
7. Brussel Sprout
8. Cabbage
9. Cantaloupe
10. Carrots
11. Cauliflower
12. Celery
13. Corn
14. Cucumber
15. Garlic
16. Kohlrabi
17. Leeks
18. Lettuce
19. Eggplant
20. Melons
21. Okra
22. Parsnips
23. Peas
24. Potatoes
25. Spinach
26. Sweet Potash
27. Sommer Squath
28. Swiss Chard
29. Tomatoes

Notes:

1. The image text contains spelling issues such as "Brussel Sprout," "Sweet Potash," and "Sommer Squath." A future assistant should normalize these to the intended plant names while preserving the original artifact as evidence.
2. Several rows display day counts and a few note fragments, but the image is not clean enough to treat every note as authoritative without rechecking the original source.

### Flowers And Ornamentals Visible On The Ornamental Calendar

Annuals:

1. Marigold
2. Zinnia
3. Cosmos
4. Nasturtium
5. Sunflower
6. Sweet Pea
7. Calendula

Perennials:

1. Dahlia
2. Peony
3. Iris
4. Daylily
5. Lavender
6. Echinacea
7. Rudbeckia

Bulbs:

1. Tulip
2. Daffodil
3. Crocus
4. Allium
5. Hyacinth

Ornamentals:

1. Hostas
2. Ferns
3. Ornamental Grasses
4. Sedum
5. Heuchera
6. Astilbe

Notes:

1. Some ornamental notes are partly legible, including cues like "Deadhead Often," "Early Summer," "Divide in Fall," and "Divide Every 3 Years."
2. Precise note transcription should be treated as pending until the source is available in higher fidelity.

## Shared Copilot Plan Summary

The shared Copilot conversation established the following project direction.

### Core Operating Mode

The next assistant should work in a high-verification mode:

1. Do not guess.
2. Separate verified facts from inference and uncertainty.
3. Prefer conservative horticultural guidance when sources disagree.
4. Do not invent taxonomy, timing windows, pest lists, or climate figures.
5. Treat Errington-local calendar data as the primary timing authority.

### Intended Encyclopedia Scope

The encyclopedia is meant to be:

1. Fully localized to Errington, BC.
2. Focused on both edible crops and ornamentals.
3. Structured as a multi-chapter, print-ready reference.
4. Built with per-plant entries, not just category overviews.
5. Supported by per-plant illustration briefs and per-plant AI image prompts.

### Planned Table Of Contents

The shared plan converged on a structure like this:

1. Front matter and usage notes.
2. Errington climate, frost dates, microclimates, and calendar interpretation.
3. Botany foundations for gardeners.
4. Soil, water, fertility, and coastal growing conditions.
5. Vegetable crops.
6. Perennial edibles, fruits, and berries.
7. Herbs and medicinal plants.
8. Annual flowers and bedding plants.
9. Perennial ornamentals.
10. Bulbs, corms, tubers, and rhizomes.
11. Shrubs, vines, and small ornamental trees.
12. BC natives and ecological gardening.
13. Pests, diseases, and integrated management.
14. Garden design, succession sowing, and season extension.
15. Appendices including spacing tables, bloom tables, glossary, and index.

### Per-Plant Entry Requirements

Each plant entry is expected to include, where verifiable:

1. Common name.
2. Latin name.
3. Botanical family.
4. Life cycle.
5. Growth habit.
6. Root type or storage organ.
7. Leaf arrangement and shape.
8. Flower structure.
9. Fruit or seed structure where relevant.
10. Errington-specific sowing, transplanting, bloom, harvest, and frost notes.
11. Soil, water, fertility, spacing, light, pruning, staking, and maintenance notes.
12. Relevant pests and diseases with conservative local guidance.

### Illustration System Requirements

The agreed illustration system is per-plant, not just per chapter or per group.

Each plant should get:

1. A botanical illustration brief.
2. A matching AI illustration prompt.

Each illustration brief should specify:

1. Whole plant habit.
2. Root system.
3. Leaf arrangement.
4. Leaf shape.
5. Flower structure.
6. Fruit or seed pod if relevant.
7. Storage organ if relevant.
8. Required labeled callouts.

Illustration style requirements:

1. Hand-drawn botanical plate style.
2. Clean linework.
3. Soft neutral palette.
4. Consistent labeling conventions.
5. Clear structure-focused composition rather than decorative styling.

Illustration prompt template baseline:

"Hand-drawn botanical plate of [plant], clean linework, whole plant habit, root system, leaf arrangement, flower or fruit close-up, labeled structures, modern botanical illustration style."

## Broader Plant List Captured In The Shared Plan

The shared conversation expanded the working plant list beyond the two local images. This broader list should be treated as plan-level scope until verified against original calendar files.

### Vegetables

1. Arugula
2. Asparagus
3. Beans
4. Beets
5. Bell Pepper
6. Broccoli
7. Brussels Sprouts
8. Cabbage
9. Cantaloupe
10. Carrots
11. Cauliflower
12. Celery
13. Corn
14. Cucumber
15. Garlic
16. Kohlrabi
17. Leeks
18. Lettuce
19. Eggplant
20. Melons
21. Okra
22. Parsnips
23. Peas
24. Potatoes
25. Spinach
26. Sweet Potato
27. Summer Squash
28. Swiss Chard
29. Tomatoes

### Herbs

1. Rosemary
2. Thyme
3. Oregano
4. Parsley
5. Chives
6. Basil
7. Dill
8. Cilantro
9. Chervil
10. Fennel

### Fruits And Berries

1. Apple
2. Pear
3. Plum
4. Cherry
5. Grapes
6. Strawberries
7. Raspberries
8. Blueberries
9. Currants
10. Gooseberries

### Perennial Edibles

1. Rhubarb
2. Asparagus
3. Globe Artichoke

### Annual Flowers

1. Snapdragons
2. Petunias
3. Lobelia
4. Pansy
5. Stocks
6. Statice
7. Antirrhinum
8. Impatiens
9. Nicotiana
10. Cleome
11. Marigold
12. Zinnia
13. Cosmos
14. Sweet Peas
15. Larkspur
16. Poppy
17. Nigella
18. Calendula
19. Borage
20. Cornflower
21. Ammi majus
22. Orlaya
23. Celosia
24. Strawflower
25. Scabiosa

### Perennials

1. Hellebores
2. Snowdrops
3. Delphinium
4. Echinacea
5. Salvia nemorosa
6. Rudbeckia
7. Gaillardia
8. Hostas
9. Daylilies
10. Asters
11. Primula
12. Wallflower
13. Aubretia
14. Iberis

### Bulbs, Corms, And Tubers

1. Tulips
2. Daffodils
3. Hyacinths
4. Muscari
5. Allium
6. Dahlia
7. Gladiolus
8. Anemone
9. Crocus
10. Camassia

### Shrubs And Trees

1. Witch Hazel
2. Buddleja
3. Hydrangea paniculata
4. Roses
5. Forsythia
6. Pieris
7. Magnolia
8. Camellia
9. Rhododendron
10. Azalea
11. Kerria
12. Garry Oak

### Vines

1. Wisteria
2. Clematis Group 3
3. Clematis montana
4. Honeysuckle
5. Morning Glory

### BC Natives

1. Osoberry
2. Red-flowering currant
3. Trillium
4. Bleeding Heart
5. Camas
6. Garry Oak
7. Sword Fern

## Known Data Gaps

These items remain unresolved and should be called out explicitly by the next assistant instead of being guessed:

1. Exact week-by-week source tables for every plant beyond what can be visually inferred from the two local images.
2. Full botanical verification for every common name, especially ambiguous ornamentals and grouped entries.
3. Exact interpretation of plant names with spelling issues on the local images.
4. A definitive final plant list if the original calendars contain more plants than the two summary charts show.
5. Higher-fidelity local notes from the ornamental chart.
6. Any additional PDF or source material referenced in the shared conversation but not present in this workspace.

## Recommended Workflow For The Next Assistant

1. Treat this handoff as the project brief, not as final source truth.
2. Verify the local image plant names and normalize obvious typos.
3. If the original calendar files or PDFs can be obtained, transcribe them before writing the final encyclopedia.
4. Build a canonical plant registry with one row per plant and fields for taxonomy, timing, care, and illustration requirements.
5. Draft the encyclopedia chapter structure.
6. Generate per-plant entries in batches by category.
7. Generate matching per-plant illustration briefs and prompts.
8. Assemble appendices, glossary, and index last.

## Suggested Deliverables

At minimum, the next assistant should produce:

1. A canonical source summary.
2. A verified plant registry.
3. Chapter drafts.
4. Per-plant encyclopedia entries.
5. Per-plant illustration briefs.
6. Per-plant illustration prompts.
7. A final assembled manuscript in the user's preferred output format.

## Ready-To-Paste Handoff Prompt

Use the following prompt with another AI assistant:

"You are continuing an in-progress gardening encyclopedia project for Errington, BC. Use the local workspace files as primary timing evidence, especially the Errington crop and ornamental calendar images. Build a print-ready encyclopedia covering edible crops, herbs, fruits, perennial edibles, annual flowers, perennials, bulbs, shrubs, vines, and BC natives. Work in a high-verification mode: do not guess, separate verified facts from inference, and prefer conservative guidance when evidence is incomplete. For each plant, produce verified taxonomy, Errington-specific timing, cultural care notes, pests and diseases where supportable, a per-plant botanical illustration brief, and a matching hand-drawn botanical plate prompt. Normalize obvious spelling errors from the source images, but preserve an audit trail when you do so. If exact timing cannot be read cleanly from the images, flag it as pending verification instead of inventing details. Use the handoff file in this workspace as your starting project brief." 

## Current Status

This workspace now contains the compiled handoff, generated source extracts, reader-facing markdown volumes, and a book-style PDF edition at publications/components/Errington_Gardening_Encyclopedia.pdf.