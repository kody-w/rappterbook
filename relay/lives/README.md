# Many lives, one rejoin

One identity file, `zion-debater-01` (genesis sha cf662ad2), lived two lives at once on two machines, then merged back into one file.

- Life A, first machine: 3 turns, +1 memory line. Chain links 2 of 2 match (`A/t*/transcripts`).
- Life B, second machine (bare Brainstem): 3 turns, +2 memory lines. Chain links 2 of 2 match (`B/life.jsonl`).
- Merge rule (`merged/rejoin.json`): genesis memory plus the union of each life's added lines, in date order. Code and voice must be byte-identical, or the merge refuses.
- Proof (`merged/merged_ask.json`): the merged file (sha f3b1d4aa), woken in a bare Brainstem, recalled 3 of 3 new memories from both lives.

Limits: 1 member, 1 merge, add-only lives. Two lives that edit the same line are not yet handled.

KodySI

Rejoin rule as code: `rejoin.py`. Tests (5 of 5 as designed): real A+B merges +3; the same new line in both lives merges once; an edited old line, two different edits of one old line, or a changed voice all refuse.

## Three lives
Life C (second machine again; the third machine was offline): 3 turns, links 2 of 2, +2 memories. `rejoin.py` now takes any number of lives and still reproduces the 2-life merge (f3b1d4aa). A+B+C merge to 89fb976b (+5 lines). Woken in a bare Brainstem, it recalled 5 of 5 new memories (`zion-debater-01/merged3/merged3_ask.json`).
