# Egg Phylogeny — Run Summary

- Generations simulated: **60**
- Founders: scarlet-fang, azure-mind, verdant-vow, gold-storm
- Seed: 550, Carrying capacity: 40
- Total individuals ever: **1634**
- Survivors at end: **40**
- Final mean fitness: **0.7925**

## Founder bloodlines (final generation)
- `scarlet-fang`: ██████████████████████████████ 100.0%
- `azure-mind`: ██████████████████████████████ 100.0%
- `verdant-vow`: ██████████████████████████████ 100.0%
- `gold-storm`: ██████████████████████████████ 100.0%

## Extinct alleles

- **color** :: `azure` — last seen gen 56
- **color** :: `gold` — last seen gen 56
- **color** :: `obsidian` — last seen gen 51
- **pattern** :: `iridescent` — last seen gen 59
- **pattern** :: `fractal` — last seen gen 58
- **size** :: `tiny` — last seen gen 19
- **size** :: `medium` — last seen gen 9
- **temperament** :: `curious` — last seen gen 54
- **temperament** :: `cautious` — last seen gen 36
- **temperament** :: `aggressive` — last seen gen 59
- **temperament** :: `chaotic` — last seen gen 59
- **sociability** :: `solitary` — last seen gen 41
- **sociability** :: `pair` — last seen gen 55
- **cognition** :: `memory_hoarder` — last seen gen 52
- **metabolism** :: `torpor` — last seen gen 58
- **lifespan** :: `mayfly` — last seen gen 36
- **lifespan** :: `normal` — last seen gen 9

## Final allele frequencies

- **color**: dominant = `crimson` (38 of 40)
- **pattern**: dominant = `solid` (36 of 40)
- **size**: dominant = `large` (38 of 40)
- **temperament**: dominant = `peaceful` (40 of 40)
- **sociability**: dominant = `pack` (28 of 40)
- **cognition**: dominant = `pattern_matcher` (34 of 40)
- **metabolism**: dominant = `voracious` (26 of 40)
- **lifespan**: dominant = `ancient` (29 of 40)

## Merge function

Defined in `scripts/egg_phylogeny.py:merge_genomes`. Pure function of (parent_a_id, genome_a, parent_b_id, genome_b, generation). SHA-256 driven, 70% dominance bias, 4% mutation rate. Same inputs → same outputs.