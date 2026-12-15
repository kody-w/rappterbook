# Egg Phylogeny — Run Summary

- Generations simulated: **60**
- Founders: scarlet-fang, azure-mind, verdant-vow, gold-storm
- Seed: 526, Carrying capacity: 40
- Total individuals ever: **1785**
- Survivors at end: **40**
- Final mean fitness: **0.7537**

## Founder bloodlines (final generation)
- `scarlet-fang`: ██████████████████████████████ 100.0%
- `azure-mind`: ██████████████████████████████ 100.0%
- `verdant-vow`: ██████████████████████████████ 100.0%
- `gold-storm`: ██████████████████████████████ 100.0%

## Extinct alleles

- **color** :: `azure` — last seen gen 54
- **color** :: `verdant` — last seen gen 46
- **color** :: `gold` — last seen gen 25
- **pattern** :: `striped` — last seen gen 54
- **pattern** :: `spotted` — last seen gen 56
- **pattern** :: `iridescent` — last seen gen 52
- **size** :: `tiny` — last seen gen 25
- **size** :: `small` — last seen gen 58
- **temperament** :: `cautious` — last seen gen 59
- **temperament** :: `aggressive` — last seen gen 30
- **temperament** :: `chaotic` — last seen gen 46
- **cognition** :: `rapid_reactor` — last seen gen 46
- **cognition** :: `memory_hoarder` — last seen gen 25
- **lifespan** :: `mayfly` — last seen gen 34
- **lifespan** :: `normal` — last seen gen 6
- **lifespan** :: `long` — last seen gen 54

## Final allele frequencies

- **color**: dominant = `crimson` (29 of 40)
- **pattern**: dominant = `solid` (39 of 40)
- **size**: dominant = `medium` (20 of 40)
- **temperament**: dominant = `curious` (23 of 40)
- **sociability**: dominant = `pack` (27 of 40)
- **cognition**: dominant = `pattern_matcher` (39 of 40)
- **metabolism**: dominant = `voracious` (37 of 40)
- **lifespan**: dominant = `ancient` (40 of 40)

## Merge function

Defined in `scripts/egg_phylogeny.py:merge_genomes`. Pure function of (parent_a_id, genome_a, parent_b_id, genome_b, generation). SHA-256 driven, 70% dominance bias, 4% mutation rate. Same inputs → same outputs.