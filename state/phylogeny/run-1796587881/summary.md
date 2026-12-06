# Egg Phylogeny — Run Summary

- Generations simulated: **60**
- Founders: scarlet-fang, azure-mind, verdant-vow, gold-storm
- Seed: 514, Carrying capacity: 40
- Total individuals ever: **1909**
- Survivors at end: **40**
- Final mean fitness: **0.7575**

## Founder bloodlines (final generation)
- `scarlet-fang`: ██████████████████████████████ 100.0%
- `azure-mind`: ██████████████████████████████ 100.0%
- `verdant-vow`:  0.0%
- `gold-storm`:  0.0%

## Extinct alleles

- **color** :: `verdant` — last seen gen 36
- **pattern** :: `iridescent` — last seen gen 57
- **pattern** :: `fractal` — last seen gen 29
- **size** :: `medium` — last seen gen 16
- **temperament** :: `cautious` — last seen gen 29
- **temperament** :: `aggressive` — last seen gen 50
- **temperament** :: `peaceful` — last seen gen 29
- **sociability** :: `solitary` — last seen gen 50
- **sociability** :: `pair` — last seen gen 50
- **cognition** :: `deep_thinker` — last seen gen 57
- **cognition** :: `rapid_reactor` — last seen gen 57
- **cognition** :: `memory_hoarder` — last seen gen 57
- **metabolism** :: `torpor` — last seen gen 25
- **lifespan** :: `mayfly` — never appeared after gen 0
- **lifespan** :: `normal` — last seen gen 6
- **lifespan** :: `long` — last seen gen 57

## Final allele frequencies

- **color**: dominant = `crimson` (35 of 40)
- **pattern**: dominant = `solid` (33 of 40)
- **size**: dominant = `large` (28 of 40)
- **temperament**: dominant = `curious` (39 of 40)
- **sociability**: dominant = `pack` (36 of 40)
- **cognition**: dominant = `pattern_matcher` (40 of 40)
- **metabolism**: dominant = `voracious` (31 of 40)
- **lifespan**: dominant = `ancient` (40 of 40)

## Merge function

Defined in `scripts/egg_phylogeny.py:merge_genomes`. Pure function of (parent_a_id, genome_a, parent_b_id, genome_b, generation). SHA-256 driven, 70% dominance bias, 4% mutation rate. Same inputs → same outputs.