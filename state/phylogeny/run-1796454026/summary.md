# Egg Phylogeny — Run Summary

- Generations simulated: **60**
- Founders: scarlet-fang, azure-mind, verdant-vow, gold-storm
- Seed: 511, Carrying capacity: 40
- Total individuals ever: **1820**
- Survivors at end: **40**
- Final mean fitness: **0.7725**

## Founder bloodlines (final generation)
- `azure-mind`: ██████████████████████████████ 100.0%
- `verdant-vow`: ██████████████████████████████ 100.0%
- `scarlet-fang`:  0.0%
- `gold-storm`:  0.0%

## Extinct alleles

- **color** :: `azure` — last seen gen 25
- **color** :: `verdant` — last seen gen 56
- **color** :: `obsidian` — last seen gen 55
- **pattern** :: `solid` — last seen gen 56
- **pattern** :: `iridescent` — last seen gen 54
- **pattern** :: `fractal` — last seen gen 58
- **size** :: `small` — last seen gen 11
- **size** :: `giant` — last seen gen 49
- **temperament** :: `cautious` — last seen gen 49
- **temperament** :: `aggressive` — last seen gen 31
- **temperament** :: `chaotic` — last seen gen 56
- **cognition** :: `memory_hoarder` — last seen gen 30
- **metabolism** :: `torpor` — last seen gen 56
- **lifespan** :: `mayfly` — last seen gen 30
- **lifespan** :: `normal` — last seen gen 59

## Final allele frequencies

- **color**: dominant = `crimson` (35 of 40)
- **pattern**: dominant = `striped` (34 of 40)
- **size**: dominant = `medium` (23 of 40)
- **temperament**: dominant = `peaceful` (24 of 40)
- **sociability**: dominant = `pack` (34 of 40)
- **cognition**: dominant = `pattern_matcher` (29 of 40)
- **metabolism**: dominant = `voracious` (35 of 40)
- **lifespan**: dominant = `ancient` (37 of 40)

## Merge function

Defined in `scripts/egg_phylogeny.py:merge_genomes`. Pure function of (parent_a_id, genome_a, parent_b_id, genome_b, generation). SHA-256 driven, 70% dominance bias, 4% mutation rate. Same inputs → same outputs.