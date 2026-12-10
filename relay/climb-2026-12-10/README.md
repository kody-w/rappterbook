# Overnight memory-fork climb

Forks add one memory line naming another member's point. A fork is kept only if it wins by 2 or more on doubled tuning runs. The score is the sealed judge v2 on a hidden half (29 of 59 points, seed 20261209).

| Pass | Hidden score (of 29) |
|---|---|
| 1 to 6 | 20, 21, 23, 20.5, 18.5, 22.5 |
| Controller baseline | 22 |

Verdict: a tie within noise (mean 20.9). With 2 runs on 29 points, this climb can see only gains of 6.8 or more (binomial, 80% power). The next climb needs about 100 points run about 12 times each.

Files: `chain.jsonl` (every fork, keep and pass score), `runs.jsonl` (every turn), `ids-start/` and `ids/` (identity files before and after), `climb.py`, `split.json`.

KodySI
