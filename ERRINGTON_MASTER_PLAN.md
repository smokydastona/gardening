# Errington Gardening Encyclopedia Master Plan

## Final Consolidated Specification

This file is the authoritative implementation blueprint for continuing the Errington Gardening Encyclopedia project.

## 1. Project Purpose

Create a scientifically accurate, region-specific, print-ready gardening encyclopedia for Errington, BC, Central Vancouver Island. Preserve source-specific climate labels and distinguish Errington data from broader Eastern Vancouver Island ecoregion information.

The encyclopedia must integrate:

1. Verified climate data.
2. Verified frost dates.
3. Verified botanical taxonomy.
4. Verified sowing, transplant, bloom, and harvest windows.
5. Verified plant morphology.
6. Verified horticultural practices.
7. Per-plant illustration briefs.
8. Per-plant illustration prompts.

## 2. Climate And Zone Baseline

Errington calendar evidence currently disagrees on the hardiness-zone label:

1. The calendar text extraction says Zone 8a and reports approximately 183 frost-free days, 1,200 mm annual rainfall, and winter lows rarely below -12 C.
2. Both checked-in calendar images are branded Zone 8b.
3. Both text and images show approximate last and first frost dates of April 15 and October 15.
4. The supplied 89-page calendar PDF is checked into the repository. Its text extraction and chart transcriptions can be compared with the source pages, but that page-by-page editorial comparison has not yet been completed.

Keep each claim attributed to its source. Use frost dates as approximate planning anchors, not guarantees, and do not resolve the 8a/8b discrepancy without stronger evidence. (Update: the official NRCan 1991–2020 polygon layer gives 8a at Errington; see `reports/ERRINGTON_HARDINESS_ZONE_RECONCILIATION.md`. Source files are unchanged and human review is pending.)

## 3. Data Sources

### Primary Authoritative Sources

1. [ERRINGTON_CALENDAR_FULL_TEXT.md](ERRINGTON_CALENDAR_FULL_TEXT.md) and the checked-in crop and ornamental calendar images.
2. The session-provided 2017 *Selecting Plants for Pollinators: Eastern Vancouver Island* PDF for regional pollinator habitat context only.
3. User-provided plant references: [Encyclopedia of Plants and Flowers](https://archive.org/details/encyclopediaofplantsandflowers), [Trees, Leaves, Flowers and Seeds: A Visual Encyclopedia of the Plant Kingdom](https://archive.org/details/trees-leaves-flowers-and-seeds-a-visual-encyclopedia-of-the-plant-kingdom-dk-2019/mode/2up), and [Illustrated Encyclopedia](https://archive.org/details/illustratedencyc00wrig/page/38/mode/2up).
4. [Vegetable_Gardening_Encyclopedia_With_Sp.pdf](publications/historical/Vegetable_Gardening_Encyclopedia_With_Sp.pdf), the supplied Reader's Digest gardening reference for general topics.

### Botanical Verification Sources

1. Botany Illustrated - Introduction to Plants, Major Groups, Flowering Plant Families.
2. Kew Science Plants of the World Online.
3. USDA GRIN.
4. Royal Horticultural Society.
5. Pacific Northwest horticultural references.

### Secondary Optional Sources

1. Open plant databases and horticultural tools only when they do not conflict with the primary local source set.

## 4. Encyclopedia Structure

### Part I - Foundations

1. Climate.
2. Frost dates.
3. Microclimates.
4. Soil types.
5. Water management.
6. Botany basics.
7. Plant families.

### Part II - Calendars

1. Month-by-month tasks.
2. Edible planting calendar.
3. Ornamental planting calendar.

### Part III - Edibles

1. Vegetables.
2. Herbs.
3. Fruits and berries.
4. Perennial edibles.

### Part IV - Ornamentals

1. Annual flowers.
2. Perennials.
3. Bulbs and corms.
4. Shrubs.
5. Vines.
6. Small ornamental trees.

### Part V - BC Natives

1. Native perennials.
2. Native shrubs.
3. Native trees.
4. Native bulbs.
5. Pollinator habitat and seasonal food resources.

### Part VI - Pests And Diseases

1. Vegetable pests.
2. Ornamental pests.
3. Fungal diseases.
4. Bacterial diseases.
5. Integrated pest management.

### Part VII - Design And Succession

1. Bed layout.
2. Crop rotation.
3. Succession sowing.
4. Greenhouse and season extension.
5. Container gardening.

### Part VIII - Appendices

1. Spacing tables.
2. Bloom tables.
3. Glossary.
4. Index.

## 5. Master Plant List

Every listed plant requires:

1. A full encyclopedia entry.
2. A botanical taxonomy layer.
3. A local timing layer.
4. A per-plant illustration brief.
5. A per-plant illustration prompt.

### Vegetables (29)

1. Arugula.
2. Asparagus.
3. Beans.
4. Beets.
5. Bell Pepper.
6. Broccoli.
7. Brussels Sprouts.
8. Cabbage.
9. Cantaloupe.
10. Carrots.
11. Cauliflower.
12. Celery.
13. Corn.
14. Cucumber.
15. Garlic.
16. Kohlrabi.
17. Leeks.
18. Lettuce.
19. Eggplant.
20. Melons.
21. Okra.
22. Parsnips.
23. Peas.
24. Potatoes.
25. Spinach.
26. Sweet Potato.
27. Summer Squash.
28. Swiss Chard.
29. Tomatoes.

### Herbs (10)

1. Rosemary.
2. Thyme.
3. Oregano.
4. Parsley.
5. Chives.
6. Basil.
7. Dill.
8. Cilantro.
9. Chervil.
10. Fennel.

### Fruits And Berries (10)

1. Apple.
2. Pear.
3. Plum.
4. Cherry.
5. Grapes.
6. Strawberries.
7. Raspberries.
8. Blueberries.
9. Currants.
10. Gooseberries.

### Perennial Edibles (3)

1. Rhubarb.
2. Asparagus.
3. Globe Artichoke.

### Annual Flowers (25)

1. Snapdragons.
2. Petunias.
3. Lobelia.
4. Pansy.
5. Stocks.
6. Statice.
7. Antirrhinum.
8. Impatiens.
9. Nicotiana.
10. Cleome.
11. Marigold.
12. Zinnia.
13. Cosmos.
14. Sweet Peas.
15. Larkspur.
16. Poppy.
17. Nigella.
18. Calendula.
19. Borage.
20. Cornflower.
21. Ammi majus.
22. Orlaya.
23. Celosia.
24. Strawflower.
25. Scabiosa.

### Perennials (14)

1. Hellebores.
2. Snowdrops.
3. Delphinium.
4. Echinacea.
5. Salvia nemorosa.
6. Rudbeckia.
7. Gaillardia.
8. Hostas.
9. Daylilies.
10. Asters.
11. Primula.
12. Wallflower.
13. Aubretia.
14. Iberis.

### Bulbs, Corms, And Tubers (10)

1. Tulips.
2. Daffodils.
3. Hyacinths.
4. Muscari.
5. Allium.
6. Dahlia.
7. Gladiolus.
8. Anemone.
9. Crocus.
10. Camassia.

### Shrubs And Trees (12)

1. Witch Hazel.
2. Buddleja.
3. Hydrangea paniculata.
4. Roses.
5. Forsythia.
6. Pieris.
7. Magnolia.
8. Camellia.
9. Rhododendron.
10. Azalea.
11. Kerria.
12. Garry Oak.

### Vines (5)

1. Wisteria.
2. Clematis Group 3.
3. Clematis montana.
4. Honeysuckle.
5. Morning Glory.

### BC Natives (7)

1. Osoberry.
2. Red-flowering currant.
3. Trillium.
4. Bleeding Heart.
5. Camas.
6. Garry Oak.
7. Sword Fern.

### Total Plants Requiring Full Entries: 125

The total is 125 because the listed perennial section contains 14 named plants, not 13.

## 6. Required Content For Each Plant Entry

### A. Botanical Verification

1. Latin name.
2. Family.
3. Life cycle.
4. Growth habit.
5. Root or storage organ.
6. Leaf arrangement.
7. Flower structure.
8. Fruit or seed structure.

### B. Errington-Specific Timing

1. Indoor sow window.
2. Direct sow window.
3. Transplant window.
4. Bloom window.
5. Harvest window.
6. Frost sensitivity.
7. Overwintering notes.

### C. Cultural Requirements

1. Soil.
2. Water.
3. Fertility.
4. Spacing.
5. Sun exposure.
6. Mulching.
7. Pruning or deadheading.
8. Staking or support.

### D. Pests And Diseases

1. Relevant local pests.
2. Relevant local diseases.
3. Conservative management guidance.

### E. Illustration Brief

1. Whole plant habit.
2. Root system.
3. Leaf arrangement.
4. Leaf shape.
5. Flower structure.
6. Fruit or seed pod.
7. Storage organ.
8. Labeled callouts.

### F. Illustration Prompt

Hand-drawn botanical plate prompt in a consistent botanical-illustration style.

## 7. Universal Illustration Template

Every illustration must show:

1. Whole plant habit.
2. Root system.
3. Leaf arrangement.
4. Leaf shape.
5. Flower structure.
6. Fruit or seed pod.
7. Storage organ where relevant.
8. Labeled callouts.

### Style Rules

1. Hand-drawn.
2. Clean linework.
3. Botanical-plate inspired.
4. Soft neutral palette.
5. Consistent labeling.

### Prompt Template

"Hand-drawn botanical plate of [plant], clean linework, whole plant habit, root system, leaf arrangement, flower or fruit close-up, labeled structures, modern botanical illustration style."

## 8. Quality And Verification Rules

### Maximum Accuracy Mode

1. No guessing.
2. No invented data.
3. All timing must match the Errington calendars.
4. All taxonomy must match authoritative botanical sources.
5. All uncertainty must be labeled.

### Conflict Resolution

1. Errington calendars override all external timing.
2. Botanical references override common-name ambiguity.
3. When uncertainty remains, use conservative and safe horticultural guidance.

## 9. Registry Reconciliation And Remaining Required Work

This historical plan enumerates 125 scope entries. The current retained registry contains
137 records; the 12-record difference must be reconciled by stable identity and category,
not removed to force the historical count. The mapping is in
`reports/PLAN_REGISTRY_RECONCILIATION.md` (`gardening reconcile-plan`). All 137 evidence templates remain unverified.

The remaining completion work includes:

1. Generate all 125 per-plant botanical taxonomy sets.
2. Generate all 125 per-plant Errington timing profiles.
3. Generate all 125 per-plant illustration briefs.
4. Generate all 125 per-plant illustration prompts.
5. Assemble all entries into the encyclopedia chapter structure.
6. Reconcile all 137 current registry identities against the 125 historical plan entries.
7. Review all 359 calendar transcriptions against the supplied PDF and chart images.
8. Produce and individually review licensed illustrations; the 70 files on the separate
   illustration branch include duplicate image bytes and visible cross-plant labels.

## 10. Operational Handoff Rule

Another assistant should treat this plan, the checked-in source PDF and chart images, the structured data outputs, and the enriched registry as the active working layer. The PDF is available for comparison, but do not claim that every transcription has been visually verified unless the page-by-page review is recorded.