# Egg Phylogeny — Run Summary

- Generations simulated: **60**
- Founders: scarlet-fang, azure-mind, verdant-vow, gold-storm
- Seed: 517, Carrying capacity: 40
- Total individuals ever: **1721**
- Survivors at end: **40**
- Final mean fitness: **0.755**

## Founder bloodlines (final generation)
- `scarlet-fang`: ██████████████████████████████ 100.0%
- `azure-mind`: ██████████████████████████████ 100.0%
- `verdant-vow`:  0.0%
- `gold-storm`:  0.0%

## Extinct alleles

- **color** :: `verdant` — last seen gen 46
- **color** :: `gold` — last seen gen 32
- **color** :: `obsidian` — last seen gen 24
- **pattern** :: `striped` — last seen gen 57
- **pattern** :: `iridescent` — last seen gen 56
- **size** :: `medium` — last seen gen 50
- **size** :: `giant` — last seen gen 47
- **temperament** :: `cautious` — last seen gen 46
- **temperament** :: `aggressive` — last seen gen 59
- **temperament** :: `chaotic` — last seen gen 57
- **sociability** :: `solitary` — last seen gen 18
- **sociability** :: `pair` — last seen gen 56
- **sociability** :: `swarm` — last seen gen 46
- **cognition** :: `rapid_reactor` — last seen gen 54
- **metabolism** :: `efficient` — last seen gen 25
- **metabolism** :: `slow_burn` — last seen gen 46
- **metabolism** :: `torpor` — last seen gen 11
- **lifespan** :: `mayfly` — last seen gen 13
- **lifespan** :: `normal` — last seen gen 33

## Final allele frequencies

- **color**: dominant = `crimson` (37 of 40)
- **pattern**: dominant = `solid` (35 of 40)
- **size**: dominant = `tiny` (17 of 40)
- **temperament**: dominant = `peaceful` (27 of 40)
- **sociability**: dominant = `pack` (40 of 40)
- **cognition**: dominant = `pattern_matcher` (25 of 40)
- **metabolism**: dominant = `voracious` (40 of 40)
- **lifespan**: dominant = `ancient` (38 of 40)

## Merge function

Defined in `scripts/egg_phylogeny.py:merge_genomes`. Pure function of (parent_a_id, genome_a, parent_b_id, genome_b, generation). SHA-256 driven, 70% dominance bias, 4% mutation rate. Same inputs → same outputs.