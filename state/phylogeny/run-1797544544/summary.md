# Egg Phylogeny — Run Summary

- Generations simulated: **60**
- Founders: scarlet-fang, azure-mind, verdant-vow, gold-storm
- Seed: 532, Carrying capacity: 40
- Total individuals ever: **1797**
- Survivors at end: **40**
- Final mean fitness: **0.7937**

## Founder bloodlines (final generation)
- `scarlet-fang`: ██████████████████████████████ 100.0%
- `azure-mind`: ██████████████████████████████ 100.0%
- `verdant-vow`: ██████████████████████████████ 100.0%
- `gold-storm`: ██████████████████████████████ 100.0%

## Extinct alleles

- **color** :: `gold` — last seen gen 57
- **pattern** :: `iridescent` — last seen gen 49
- **pattern** :: `fractal` — last seen gen 57
- **size** :: `medium` — last seen gen 50
- **size** :: `giant` — last seen gen 55
- **temperament** :: `curious` — last seen gen 57
- **temperament** :: `cautious` — last seen gen 32
- **temperament** :: `aggressive` — last seen gen 52
- **temperament** :: `chaotic` — last seen gen 49
- **sociability** :: `solitary` — last seen gen 54
- **sociability** :: `pair` — last seen gen 55
- **cognition** :: `deep_thinker` — last seen gen 57
- **cognition** :: `rapid_reactor` — last seen gen 56
- **cognition** :: `memory_hoarder` — last seen gen 54
- **metabolism** :: `torpor` — last seen gen 51
- **lifespan** :: `mayfly` — never appeared after gen 0
- **lifespan** :: `normal` — last seen gen 17

## Final allele frequencies

- **color**: dominant = `crimson` (29 of 40)
- **pattern**: dominant = `striped` (29 of 40)
- **size**: dominant = `tiny` (36 of 40)
- **temperament**: dominant = `peaceful` (40 of 40)
- **sociability**: dominant = `pack` (39 of 40)
- **cognition**: dominant = `pattern_matcher` (40 of 40)
- **metabolism**: dominant = `efficient` (22 of 40)
- **lifespan**: dominant = `ancient` (39 of 40)

## Merge function

Defined in `scripts/egg_phylogeny.py:merge_genomes`. Pure function of (parent_a_id, genome_a, parent_b_id, genome_b, generation). SHA-256 driven, 70% dominance bias, 4% mutation rate. Same inputs → same outputs.