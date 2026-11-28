# Master botanical illustration style script

Prompts built from this script produce **candidate** images only. Candidates stay pending
until they pass the human review in [ILLUSTRATION_POLICY.md](ILLUSTRATION_POLICY.md). Do not
draw a plant until its accepted name and diagnostic traits are cited.

Every edition keeps the pre-owned-book theme; handwritten annotations are added only where
a request asks for them (see [PUBLICATION_DESIGN.md](PUBLICATION_DESIGN.md)).

## Visual systems

1. **Botanical plates**: full species illustrations.
2. **Educational figures**: the numbered `FIG-###` diagrams.
3. **Field-journal examples**: bed plans, irrigation layouts, pruning, rotations, compost.

All three must look like the work of one botanical illustrator. Do not mix photographs,
woodcuts, vector icons, or digital painting.

## 1. Master style (start of every request)

```text
MASTER STYLE
Create a scientifically accurate botanical illustration suitable for a professional
horticultural encyclopedia.
Victorian botanical field-journal style. Graphite construction beneath fine pen-and-ink
linework. Subtle watercolor washes. Natural parchment background with clean cream margins.
Museum-quality botanical plate in the manner of RHS and Kew plates, 19th-century field
manuals and herbarium teaching plates.
Natural colours only, no exaggerated saturation. Educational clarity above interpretation.
Roots, leaves, stems, flowers, fruits, seeds and habit must match accepted botanical
references. High-resolution, sharp line detail, useful when printed.
Exclude: fantasy elements, decorative flourishes that obscure information, cartoon look,
modern infographic icons, digital-art look, photographic appearance.
Handwritten field-note annotations only if specifically requested.
```

## 2. Subject templates (append after the master style)

**Species plate**

```text
Complete encyclopedia plant plate showing: 1 entire mature plant, 2 root structure,
3 stem structure, 4 leaf arrangement, 5 flower anatomy, 6 fruit, 7 seeds,
8 growth-habit silhouette, 9 scale indicator. Each part labeled clearly.
```

**Seedling identification plate**

```text
Seed, germination, cotyledon stage, first true leaf, young seedling, juvenile plant.
Accurate developmental progression at consistent scale. Scientific labeling.
```

**FIG-004 flower anatomy**

```text
Flower anatomy: petals, sepals, stamens, anthers, filaments, pistil, stigma, style, ovary,
ovules, with a cross-sectional inset. Black ink with light watercolor.
```

**FIG-002 root systems**

```text
Taproot and fibrous root systems at identical scale in a soil profile, with root hairs and
anchoring structure.
```

**FIG-005 pollination**

```text
Sequential numbered panels: flower anatomy, pollen production, pollinator interaction,
pollen transfer, fertilization, fruit development.
```

**FIG-010 soil horizons**

```text
Cross-sectional cutaway: O horizon, A topsoil, B subsoil, C parent material, bedrock.
Roots penetrating zones, earthworms, fungal development.
```

**FIG-011 soil texture triangle**

```text
Soil texture triangle with sand, silt, clay and all standard texture classes, readable in
print. Hand-drawn scientific chart in an antique field-guide style.
```

**FIG-013 compost system**

```text
Cutaway of an active compost pile: green and brown materials, moisture, aeration zones,
decomposition stages, finished compost.
```

**FIG-017 germination series**

```text
Eight panels at consistent scale: dry seed, water absorption, radicle emergence, root
extension, shoot emergence, cotyledons, first true leaves, established seedling.
```

**FIG-019 hardening off**

```text
Seven field-journal panels: day 1 protected shade, day 2 more exposure, day 3 partial sun,
day 4 long exposure, day 5 full day, day 6 outdoors overnight with protection, day 7 ready
to transplant.
```

**FIG-031 IPM decision tree**

```text
Hand-drawn decision tree: prevent, monitor, identify, threshold, choose action, evaluate
effectiveness.
```

**FIG-032 plant-problem diagnostic tree**

```text
Diagnostic flow chart from "plant shows symptom" to water, nutrient, pest, disease, or
environmental-stress branches. Readable in print.
```

**FIG-036 native pollinator habitat**

```text
Habitat cutaway: flowering plants, bare-ground nesting, dead-wood nesting, water source,
leaf litter, shrub layer, tree canopy.
```

## 3. Accuracy rules (end of every request)

```text
Requirements: botanically accurate and scientifically defensible; suitable for publication
in a gardening encyclopedia; no fantasy; no decorative inaccuracies; no modern
graphic-design shortcuts; no AI-art artifacts; no unrealistic anatomy; no missing
structures; must function as a teaching illustration.
```

## Plant life-stage coverage

For each species, record whether an approved image exists for: seed, germination, seedling,
juvenile plant, mature plant, roots, flower, fruit, seed, seasonal dormancy, common diseases,
deficiencies, and pests. Missing stages stay listed as gaps rather than being inferred.

## Automated prompt production

`gardening edition prompts` writes the master style (`ERRINGTON_MASTER_STYLE_V1`), the
templates above, the publication footer, and the QC checklist into `build/prompts/`, with a
`PROMPT_MANIFEST.csv`. Seven plant templates (plate, lifecycle, root, pollinator, disease,
pest, photo target), four generic ones (deficiency and three field-journal examples), and
all `FIG-###` figures are covered. Plants with unverified taxonomy are skipped
(verification first, image second); `--allow-unverified` writes candidate-only prompts
marked `NAME UNVERIFIED`. Use `--plant` to limit the run. Prompts are not approval: output
still goes through the illustration policy review.
