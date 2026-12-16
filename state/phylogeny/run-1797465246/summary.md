# Egg Phylogeny — Run Summary

- Generations simulated: **60**
- Founders: scarlet-fang, azure-mind, verdant-vow, gold-storm
- Seed: 529, Carrying capacity: 40
- Total individuals ever: **1960**
- Survivors at end: **40**
- Final mean fitness: **0.7688**

## Founder bloodlines (final generation)
- `scarlet-fang`: ██████████████████████████████ 100.0%
- `azure-mind`: ██████████████████████████████ 100.0%
- `verdant-vow`: ██████████████████████████████ 100.0%
- `gold-storm`: ██████████████████████████████ 100.0%

## Extinct alleles

- **color** :: `azure` — last seen gen 46
- **color** :: `verdant` — last seen gen 55
- **color** :: `obsidian` — last seen gen 57
- **pattern** :: `solid` — last seen gen 58
- **pattern** :: `iridescent` — last seen gen 57
- **pattern** :: `fractal` — last seen gen 59
- **size** :: `small` — last seen gen 55
- **size** :: `giant` — last seen gen 47
- **temperament** :: `curious` — last seen gen 57
- **temperament** :: `cautious` — last seen gen 56
- **temperament** :: `aggressive` — last seen gen 53
- **temperament** :: `chaotic` — last seen gen 57
- **sociability** :: `solitary` — last seen gen 49
- **sociability** :: `pair` — last seen gen 34
- **cognition** :: `rapid_reactor` — last seen gen 34
- **cognition** :: `memory_hoarder` — last seen gen 57
- **metabolism** :: `efficient` — last seen gen 49
- **lifespan** :: `mayfly` — last seen gen 36
- **lifespan** :: `normal` — last seen gen 58
- **lifespan** :: `long` — last seen gen 58

## Final allele frequencies

- **color**: dominant = `crimson` (37 of 40)
- **pattern**: dominant = `striped` (29 of 40)
- **size**: dominant = `tiny` (29 of 40)
- **temperament**: dominant = `peaceful` (40 of 40)
- **sociability**: dominant = `pack` (36 of 40)
- **cognition**: dominant = `pattern_matcher` (39 of 40)
- **metabolism**: dominant = `voracious` (34 of 40)
- **lifespan**: dominant = `ancient` (40 of 40)

## Merge function

Defined in `scripts/egg_phylogeny.py:merge_genomes`. Pure function of (parent_a_id, genome_a, parent_b_id, genome_b, generation). SHA-256 driven, 70% dominance bias, 4% mutation rate. Same inputs → same outputs.