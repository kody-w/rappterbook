# Egg Phylogeny — Run Summary

- Generations simulated: **60**
- Founders: scarlet-fang, azure-mind, verdant-vow, gold-storm
- Seed: 577, Carrying capacity: 40
- Total individuals ever: **1810**
- Survivors at end: **40**
- Final mean fitness: **0.75**

## Founder bloodlines (final generation)
- `scarlet-fang`: ██████████████████████████████ 100.0%
- `azure-mind`: ██████████████████████████████ 100.0%
- `verdant-vow`: ██████████████████████████████ 100.0%
- `gold-storm`: ██████████████████████████████ 100.0%

## Extinct alleles

- **color** :: `verdant` — last seen gen 55
- **pattern** :: `fractal` — last seen gen 44
- **size** :: `small` — last seen gen 51
- **temperament** :: `curious` — last seen gen 55
- **temperament** :: `cautious` — last seen gen 53
- **temperament** :: `aggressive` — last seen gen 32
- **temperament** :: `chaotic` — last seen gen 50
- **sociability** :: `solitary` — last seen gen 12
- **sociability** :: `pair` — last seen gen 49
- **cognition** :: `deep_thinker` — last seen gen 55
- **cognition** :: `rapid_reactor` — last seen gen 44
- **cognition** :: `memory_hoarder` — last seen gen 53
- **metabolism** :: `slow_burn` — last seen gen 52
- **lifespan** :: `mayfly` — last seen gen 33
- **lifespan** :: `normal` — last seen gen 55
- **lifespan** :: `long` — last seen gen 53

## Final allele frequencies

- **color**: dominant = `crimson` (33 of 40)
- **pattern**: dominant = `solid` (35 of 40)
- **size**: dominant = `medium` (28 of 40)
- **temperament**: dominant = `peaceful` (40 of 40)
- **sociability**: dominant = `pack` (37 of 40)
- **cognition**: dominant = `pattern_matcher` (40 of 40)
- **metabolism**: dominant = `efficient` (21 of 40)
- **lifespan**: dominant = `ancient` (40 of 40)

## Merge function

Defined in `scripts/egg_phylogeny.py:merge_genomes`. Pure function of (parent_a_id, genome_a, parent_b_id, genome_b, generation). SHA-256 driven, 70% dominance bias, 4% mutation rate. Same inputs → same outputs.