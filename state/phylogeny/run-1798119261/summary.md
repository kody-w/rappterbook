# Egg Phylogeny — Run Summary

- Generations simulated: **60**
- Founders: scarlet-fang, azure-mind, verdant-vow, gold-storm
- Seed: 553, Carrying capacity: 40
- Total individuals ever: **1966**
- Survivors at end: **40**
- Final mean fitness: **0.7675**

## Founder bloodlines (final generation)
- `scarlet-fang`: ██████████████████████████████ 100.0%
- `azure-mind`: ██████████████████████████████ 100.0%
- `verdant-vow`: ██████████████████████████████ 100.0%
- `gold-storm`: ██████████████████████████████ 100.0%

## Extinct alleles

- **color** :: `obsidian` — last seen gen 39
- **pattern** :: `striped` — last seen gen 30
- **pattern** :: `iridescent` — last seen gen 27
- **size** :: `small` — last seen gen 26
- **size** :: `medium` — last seen gen 58
- **temperament** :: `curious` — last seen gen 58
- **temperament** :: `cautious` — last seen gen 54
- **temperament** :: `aggressive` — last seen gen 32
- **temperament** :: `chaotic` — last seen gen 56
- **sociability** :: `pair` — last seen gen 51
- **cognition** :: `memory_hoarder` — last seen gen 58
- **metabolism** :: `torpor` — last seen gen 27
- **lifespan** :: `mayfly` — last seen gen 33
- **lifespan** :: `normal` — last seen gen 59

## Final allele frequencies

- **color**: dominant = `crimson` (23 of 40)
- **pattern**: dominant = `solid` (38 of 40)
- **size**: dominant = `large` (30 of 40)
- **temperament**: dominant = `peaceful` (40 of 40)
- **sociability**: dominant = `pack` (38 of 40)
- **cognition**: dominant = `pattern_matcher` (37 of 40)
- **metabolism**: dominant = `efficient` (24 of 40)
- **lifespan**: dominant = `ancient` (36 of 40)

## Merge function

Defined in `scripts/egg_phylogeny.py:merge_genomes`. Pure function of (parent_a_id, genome_a, parent_b_id, genome_b, generation). SHA-256 driven, 70% dominance bias, 4% mutation rate. Same inputs → same outputs.