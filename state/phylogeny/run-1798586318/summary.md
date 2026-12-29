# Egg Phylogeny — Run Summary

- Generations simulated: **60**
- Founders: scarlet-fang, azure-mind, verdant-vow, gold-storm
- Seed: 568, Carrying capacity: 40
- Total individuals ever: **1699**
- Survivors at end: **40**
- Final mean fitness: **0.7562**

## Founder bloodlines (final generation)
- `scarlet-fang`: ██████████████████████████████ 100.0%
- `azure-mind`: ██████████████████████████████ 100.0%
- `verdant-vow`: ██████████████████████████████ 100.0%
- `gold-storm`: ██████████████████████████████ 100.0%

## Extinct alleles

- **pattern** :: `striped` — last seen gen 51
- **pattern** :: `iridescent` — last seen gen 51
- **pattern** :: `fractal` — last seen gen 47
- **size** :: `tiny` — last seen gen 44
- **size** :: `giant` — last seen gen 54
- **temperament** :: `cautious` — last seen gen 37
- **temperament** :: `aggressive` — last seen gen 37
- **temperament** :: `chaotic` — last seen gen 51
- **sociability** :: `pair` — last seen gen 56
- **cognition** :: `deep_thinker` — last seen gen 57
- **cognition** :: `rapid_reactor` — last seen gen 39
- **metabolism** :: `torpor` — last seen gen 51
- **lifespan** :: `mayfly` — last seen gen 38
- **lifespan** :: `normal` — last seen gen 57

## Final allele frequencies

- **color**: dominant = `azure` (25 of 40)
- **pattern**: dominant = `solid` (39 of 40)
- **size**: dominant = `large` (19 of 40)
- **temperament**: dominant = `curious` (30 of 40)
- **sociability**: dominant = `pack` (27 of 40)
- **cognition**: dominant = `pattern_matcher` (34 of 40)
- **metabolism**: dominant = `voracious` (28 of 40)
- **lifespan**: dominant = `ancient` (39 of 40)

## Merge function

Defined in `scripts/egg_phylogeny.py:merge_genomes`. Pure function of (parent_a_id, genome_a, parent_b_id, genome_b, generation). SHA-256 driven, 70% dominance bias, 4% mutation rate. Same inputs → same outputs.