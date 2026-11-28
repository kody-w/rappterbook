# Egg Phylogeny — Run Summary

- Generations simulated: **60**
- Founders: scarlet-fang, azure-mind, verdant-vow, gold-storm
- Seed: 502, Carrying capacity: 40
- Total individuals ever: **1814**
- Survivors at end: **40**
- Final mean fitness: **0.7688**

## Founder bloodlines (final generation)
- `scarlet-fang`: ██████████████████████████████ 100.0%
- `azure-mind`: ██████████████████████████████ 100.0%
- `verdant-vow`: ██████████████████████████████ 100.0%
- `gold-storm`: ██████████████████████████████ 100.0%

## Extinct alleles

- **color** :: `gold` — last seen gen 43
- **color** :: `obsidian` — last seen gen 52
- **pattern** :: `spotted` — last seen gen 53
- **pattern** :: `fractal` — last seen gen 54
- **size** :: `medium` — last seen gen 51
- **size** :: `giant` — last seen gen 53
- **temperament** :: `curious` — last seen gen 56
- **temperament** :: `cautious` — last seen gen 31
- **temperament** :: `aggressive` — last seen gen 31
- **temperament** :: `chaotic` — last seen gen 54
- **sociability** :: `solitary` — last seen gen 16
- **sociability** :: `pair` — last seen gen 49
- **sociability** :: `swarm` — last seen gen 54
- **cognition** :: `deep_thinker` — last seen gen 56
- **cognition** :: `rapid_reactor` — last seen gen 42
- **cognition** :: `memory_hoarder` — last seen gen 56
- **metabolism** :: `torpor` — last seen gen 51
- **lifespan** :: `mayfly` — last seen gen 1
- **lifespan** :: `normal` — last seen gen 53
- **lifespan** :: `long` — last seen gen 53

## Final allele frequencies

- **color**: dominant = `azure` (23 of 40)
- **pattern**: dominant = `solid` (37 of 40)
- **size**: dominant = `large` (32 of 40)
- **temperament**: dominant = `peaceful` (40 of 40)
- **sociability**: dominant = `pack` (40 of 40)
- **cognition**: dominant = `pattern_matcher` (40 of 40)
- **metabolism**: dominant = `efficient` (24 of 40)
- **lifespan**: dominant = `ancient` (40 of 40)

## Merge function

Defined in `scripts/egg_phylogeny.py:merge_genomes`. Pure function of (parent_a_id, genome_a, parent_b_id, genome_b, generation). SHA-256 driven, 70% dominance bias, 4% mutation rate. Same inputs → same outputs.