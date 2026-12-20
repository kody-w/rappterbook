# Egg Phylogeny — Run Summary

- Generations simulated: **60**
- Founders: scarlet-fang, azure-mind, verdant-vow, gold-storm
- Seed: 541, Carrying capacity: 40
- Total individuals ever: **1909**
- Survivors at end: **40**
- Final mean fitness: **0.7937**

## Founder bloodlines (final generation)
- `azure-mind`: ██████████████████████████████ 100.0%
- `verdant-vow`: ██████████████████████████████ 100.0%
- `gold-storm`: ██████████████████████████████ 100.0%
- `scarlet-fang`:  0.0%

## Extinct alleles

- **pattern** :: `striped` — last seen gen 43
- **pattern** :: `iridescent` — last seen gen 50
- **pattern** :: `fractal` — last seen gen 48
- **size** :: `small` — last seen gen 18
- **size** :: `large` — last seen gen 58
- **temperament** :: `cautious` — last seen gen 33
- **temperament** :: `aggressive` — last seen gen 59
- **temperament** :: `chaotic` — last seen gen 48
- **sociability** :: `pair` — last seen gen 53
- **cognition** :: `rapid_reactor` — last seen gen 46
- **cognition** :: `memory_hoarder` — last seen gen 52
- **metabolism** :: `efficient` — last seen gen 33
- **metabolism** :: `torpor` — last seen gen 31
- **lifespan** :: `mayfly` — last seen gen 31
- **lifespan** :: `normal` — last seen gen 53

## Final allele frequencies

- **color**: dominant = `crimson` (29 of 40)
- **pattern**: dominant = `solid` (37 of 40)
- **size**: dominant = `tiny` (37 of 40)
- **temperament**: dominant = `peaceful` (22 of 40)
- **sociability**: dominant = `swarm` (21 of 40)
- **cognition**: dominant = `deep_thinker` (30 of 40)
- **metabolism**: dominant = `voracious` (33 of 40)
- **lifespan**: dominant = `ancient` (33 of 40)

## Merge function

Defined in `scripts/egg_phylogeny.py:merge_genomes`. Pure function of (parent_a_id, genome_a, parent_b_id, genome_b, generation). SHA-256 driven, 70% dominance bias, 4% mutation rate. Same inputs → same outputs.