"""Edition specification: volumes, plant-profile fields, photo stages, and journal sheets."""

from __future__ import annotations

VOLUMES = (
    (
        "I",
        "Gardening Foundations",
        "Plant biology, climate, soils, water, tools, garden design, planning, season extension, "
        "greenhouses, raised beds, containers, composting, pollinators",
    ),
    (
        "II",
        "The Complete Grower's Handbook",
        "Seed starting, propagation, hardening off, pruning, training, crop rotation, intercropping, "
        "fertilization, irrigation, harvest, storage, preservation",
    ),
    ("III", "Plant Encyclopedia", "A complete, unabbreviated profile for every plant"),
    (
        "IV",
        "Plant Identification Atlas",
        "Growth stages, seedlings, flowers, roots, seeds, diseases, deficiencies, pests",
    ),
    (
        "V",
        "Monthly Garden Almanac",
        "Month, week, and season schedules for growing, harvest, and maintenance",
    ),
)

# Registry columns that can supply a recorded (still unverified) value for a profile field.
PROFILE_SECTIONS: dict[str, dict[str, str | None]] = {
    "Identity": {
        "Common names": "display_name",
        "Scientific name": "latin_name",
        "Authority": None,
        "Family": "family",
        "Subfamily": None,
        "Cultivar": None,
        "Trade names": None,
        "Native distribution": None,
        "Introduced range": None,
        "Synonyms": None,
        "Taxonomic history": None,
    },
    "Botany": {
        "Life cycle": "life_cycle",
        "Growth habit": "growth_habit",
        "Root structure": "root_or_storage_organ",
        "Stem structure": None,
        "Leaf morphology": "leaf_arrangement_shape",
        "Flower morphology": "flower_structure",
        "Fruit type": "fruit_seed_structure",
        "Seed type": "fruit_seed_structure",
        "Pollination system": None,
        "Reproductive strategy": None,
    },
    "Growing requirements": {
        "Hardiness": "frost_notes",
        "Heat tolerance": None,
        "Chill requirements": None,
        "Light requirements": "light_notes",
        "Water requirements": "water_notes",
        "Soil preference": "soil_notes",
        "Drainage preference": "soil_notes",
        "pH range": None,
        "Humidity preference": None,
        "Wind tolerance": None,
        "Salt tolerance": None,
        "Drought tolerance": None,
        "Flood tolerance": None,
    },
    "Propagation": {
        "Seed": None,
        "Division": None,
        "Root cuttings": None,
        "Stem cuttings": None,
        "Layering": None,
        "Grafting": None,
        "Tissue culture": None,
    },
    "Cultivation": {
        "Spacing": "spacing_notes",
        "Pruning": "maintenance_notes",
        "Training": None,
        "Trellising": None,
        "Pinching": None,
        "Deadheading": None,
        "Mulching": None,
        "Companion planting": None,
        "Rotation concerns": None,
        "Container culture": None,
        "Greenhouse culture": None,
    },
    "Problems": {
        "Diseases": "pests_diseases",
        "Viruses": None,
        "Fungi": None,
        "Bacteria": None,
        "Physiological disorders": None,
        "Pests": "pests_diseases",
        "Beneficial insects": None,
        "Wildlife damage": None,
        "Weed competition": None,
    },
    "Harvest": {
        "When": "harvest_window",
        "How": None,
        "Best stage": None,
        "Storage": None,
        "Shelf life": None,
        "Curing": None,
        "Freezing": None,
        "Drying": None,
        "Fermentation": None,
        "Canning": None,
    },
}

PLACEHOLDER_MARKERS = ("species-specific", "should be resolved", "verify the exact")

PHOTO_STAGES = (
    "seed",
    "germination",
    "seedling",
    "juvenile plant",
    "mature plant",
    "root system",
    "flower",
    "fruit",
    "seed (mature)",
    "seasonal dormancy",
    "common diseases",
    "common deficiencies",
    "common pests",
)

JOURNAL_SHEETS = {
    "bed-map": ("Bed ID", "Dimensions", "Sun exposure", "Soil notes", "Planting grid / sketch"),
    "yearly-plan": ("Month", "Bed", "Crop", "Task", "Source or observation", "Done"),
    "sowing-log": ("Date", "Crop", "Cultivar", "Method", "Depth", "Spacing", "Seed lot", "Notes"),
    "transplant-log": ("Date", "Crop", "Cultivar", "Bed", "Seedling age", "Hardened off", "Notes"),
    "harvest-log": ("Date", "Crop", "Cultivar", "Bed", "Quantity", "Stage", "Storage", "Notes"),
    "soil-test-log": (
        "Date",
        "Bed",
        "pH",
        "Nitrogen",
        "Phosphorus",
        "Potassium",
        "Organic matter",
        "Amendments",
    ),
    "weather-log": ("Date", "Low", "High", "Rain", "Frost", "Wind", "Observation"),
    "pest-log": ("Date", "Bed", "Plant", "Symptom", "Identification", "Action", "Outcome"),
    "cultivar-trial-sheet": (
        "Cultivar",
        "Sow date",
        "Germination",
        "Vigour",
        "Yield",
        "Flavour or quality",
        "Verdict",
    ),
    "perennial-maintenance-sheet": (
        "Plant",
        "Location",
        "Pruning",
        "Division",
        "Feeding",
        "Mulch",
        "Notes",
    ),
}

REFERENCE_TABLES = {
    "vegetable-quick-reference": (
        "plant_id",
        "spacing",
        "depth",
        "germination_temperature",
        "transplant_age",
        "harvest_time",
        "claim_ids",
    ),
    "flower-quick-reference": (
        "plant_id",
        "bloom_period",
        "height",
        "pollinator_value",
        "division_schedule",
        "claim_ids",
    ),
    "fruit-quick-reference": (
        "plant_id",
        "chill_hours",
        "pruning_type",
        "pollination_requirements",
        "claim_ids",
    ),
    "soil-reference": ("topic", "range_or_symptom", "amendment_effect", "claim_ids"),
    "seed-viability": ("plant_id", "viability_years", "storage_conditions", "claim_ids"),
}
