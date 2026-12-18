# Egg Phylogeny — Run Summary

- Generations simulated: **60**
- Founders: scarlet-fang, azure-mind, verdant-vow, gold-storm
- Seed: 535, Carrying capacity: 40
- Total individuals ever: **1946**
- Survivors at end: **40**
- Final mean fitness: **0.7588**

## Founder bloodlines (final generation)
- `scarlet-fang`: ██████████████████████████████ 100.0%
- `azure-mind`: ██████████████████████████████ 100.0%
- `verdant-vow`: ██████████████████████████████ 100.0%
- `gold-storm`: ██████████████████████████████ 100.0%

## Extinct alleles

- **color** :: `azure` — last seen gen 42
- **color** :: `verdant` — last seen gen 31
- **color** :: `gold` — last seen gen 31
- **pattern** :: `spotted` — last seen gen 53
- **pattern** :: `iridescent` — last seen gen 32
- **pattern** :: `fractal` — last seen gen 41
- **size** :: `giant` — last seen gen 42
- **temperament** :: `cautious` — last seen gen 59
- **temperament** :: `aggressive` — last seen gen 52
- **temperament** :: `chaotic` — last seen gen 25
- **sociability** :: `pair` — last seen gen 56
- **cognition** :: `memory_hoarder` — last seen gen 58
- **lifespan** :: `mayfly` — last seen gen 6
- **lifespan** :: `normal` — last seen gen 19

## Final allele frequencies

- **color**: dominant = `crimson` (38 of 40)
- **pattern**: dominant = `solid` (29 of 40)
- **size**: dominant = `tiny` (21 of 40)
- **temperament**: dominant = `curious` (36 of 40)
- **sociability**: dominant = `pack` (28 of 40)
- **cognition**: dominant = `pattern_matcher` (34 of 40)
- **metabolism**: dominant = `voracious` (34 of 40)
- **lifespan**: dominant = `ancient` (38 of 40)

## Merge function

Defined in `scripts/egg_phylogeny.py:merge_genomes`. Pure function of (parent_a_id, genome_a, parent_b_id, genome_b, generation). SHA-256 driven, 70% dominance bias, 4% mutation rate. Same inputs → same outputs.