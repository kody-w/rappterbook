# Egg Phylogeny — Run Summary

- Generations simulated: **60**
- Founders: scarlet-fang, azure-mind, verdant-vow, gold-storm
- Seed: 544, Carrying capacity: 40
- Total individuals ever: **1910**
- Survivors at end: **40**
- Final mean fitness: **0.75**

## Founder bloodlines (final generation)
- `scarlet-fang`: ██████████████████████████████ 100.0%
- `azure-mind`: ██████████████████████████████ 100.0%
- `verdant-vow`: ██████████████████████████████ 100.0%
- `gold-storm`: ██████████████████████████████ 100.0%

## Extinct alleles

- **color** :: `verdant` — last seen gen 56
- **color** :: `gold` — last seen gen 35
- **pattern** :: `striped` — last seen gen 53
- **pattern** :: `fractal` — last seen gen 49
- **size** :: `medium` — last seen gen 16
- **temperament** :: `curious` — last seen gen 58
- **temperament** :: `cautious` — last seen gen 56
- **temperament** :: `aggressive` — last seen gen 27
- **temperament** :: `chaotic` — last seen gen 56
- **sociability** :: `solitary` — last seen gen 57
- **sociability** :: `pair` — last seen gen 35
- **cognition** :: `deep_thinker` — last seen gen 58
- **cognition** :: `rapid_reactor` — last seen gen 54
- **cognition** :: `memory_hoarder` — last seen gen 57
- **metabolism** :: `slow_burn` — last seen gen 49
- **lifespan** :: `mayfly` — last seen gen 35
- **lifespan** :: `normal` — last seen gen 58
- **lifespan** :: `long` — last seen gen 55

## Final allele frequencies

- **color**: dominant = `azure` (34 of 40)
- **pattern**: dominant = `solid` (26 of 40)
- **size**: dominant = `tiny` (37 of 40)
- **temperament**: dominant = `peaceful` (40 of 40)
- **sociability**: dominant = `pack` (37 of 40)
- **cognition**: dominant = `pattern_matcher` (40 of 40)
- **metabolism**: dominant = `voracious` (27 of 40)
- **lifespan**: dominant = `ancient` (40 of 40)

## Merge function

Defined in `scripts/egg_phylogeny.py:merge_genomes`. Pure function of (parent_a_id, genome_a, parent_b_id, genome_b, generation). SHA-256 driven, 70% dominance bias, 4% mutation rate. Same inputs → same outputs.