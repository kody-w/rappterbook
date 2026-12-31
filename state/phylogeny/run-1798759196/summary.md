# Egg Phylogeny — Run Summary

- Generations simulated: **60**
- Founders: scarlet-fang, azure-mind, verdant-vow, gold-storm
- Seed: 574, Carrying capacity: 40
- Total individuals ever: **1847**
- Survivors at end: **40**
- Final mean fitness: **0.7863**

## Founder bloodlines (final generation)
- `azure-mind`: ██████████████████████████████ 100.0%
- `verdant-vow`: ██████████████████████████████ 100.0%
- `scarlet-fang`:  0.0%
- `gold-storm`:  0.0%

## Extinct alleles

- **color** :: `azure` — last seen gen 46
- **color** :: `gold` — last seen gen 56
- **color** :: `obsidian` — last seen gen 46
- **pattern** :: `striped` — last seen gen 45
- **pattern** :: `spotted` — last seen gen 54
- **pattern** :: `iridescent` — last seen gen 45
- **pattern** :: `fractal` — last seen gen 56
- **size** :: `tiny` — last seen gen 59
- **size** :: `giant` — last seen gen 46
- **temperament** :: `cautious` — last seen gen 34
- **temperament** :: `aggressive` — last seen gen 59
- **temperament** :: `chaotic` — last seen gen 54
- **sociability** :: `pair` — last seen gen 53
- **cognition** :: `rapid_reactor` — last seen gen 46
- **cognition** :: `memory_hoarder` — last seen gen 57
- **lifespan** :: `mayfly` — last seen gen 8
- **lifespan** :: `normal` — last seen gen 57

## Final allele frequencies

- **color**: dominant = `crimson` (39 of 40)
- **pattern**: dominant = `solid` (40 of 40)
- **size**: dominant = `small` (32 of 40)
- **temperament**: dominant = `curious` (26 of 40)
- **sociability**: dominant = `swarm` (19 of 40)
- **cognition**: dominant = `pattern_matcher` (39 of 40)
- **metabolism**: dominant = `voracious` (28 of 40)
- **lifespan**: dominant = `ancient` (39 of 40)

## Merge function

Defined in `scripts/egg_phylogeny.py:merge_genomes`. Pure function of (parent_a_id, genome_a, parent_b_id, genome_b, generation). SHA-256 driven, 70% dominance bias, 4% mutation rate. Same inputs → same outputs.