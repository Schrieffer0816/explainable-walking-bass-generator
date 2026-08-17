# Building transition matrices - 2026-08-17

## Why I built the matrices

The uniform-random generator gives every available chord tone the same chance.
The FiloBass sequence extraction gave me 4,367 examples of four-beat role
sequences. I needed to count these examples before a new generator could use
patterns found in the data.

## What I built

I added `scripts/build_transition_matrices.py`. The script uses the relative
sequences from the previous step and keeps the three chord types separate:

```text
m7, 7, maj7
```

For each chord type, it counts:

- the role played on beat 1;
- the transition from beat 1 to beat 2;
- the transition from beat 2 to beat 3;
- the transition from beat 3 to beat 4.

It saves both the observed count and the conditional probability. A transition
probability is calculated as:

```text
one next-role count / all next-role counts from the same current role
```

The generated result is saved in `data/transition_matrices.json`.

## Results

The script used all 4,367 extracted sequences:

| Chord type | Sequences |
| ---------- | --------: |
| `m7`       |     1,613 |
| `7`        |     1,805 |
| `maj7`     |       949 |

The most common starting role for all three chord types was `root`:

| Chord type | Root starts | Probability |
| ---------- | ----------: | ----------: |
| `m7`       |       1,194 |       74.0% |
| `7`        |       1,104 |       61.2% |
| `maj7`     |         649 |       68.4% |

For example, among the 1,194 `m7` bars that started on `root`, 454 moved to
role `2` on beat 2. This gives the transition a probability of about 38.0%.

These values come from the selected FiloBass bars. I did not manually change
the probabilities to make them look more musical.

## Current limits

The matrices only describe the three transitions inside a four-beat bar. They
do not yet describe:

- the move from beat 4 into the next bar;
- which octave should be used;
- how to avoid large jumps or repeated notes;
- transitions that never appeared in the selected data.

These limits are important because a probability matrix alone does not ensure
that a complete bass line will sound smooth.

## Next step

The next step is to build the first probability-based generator. It will sample
a starting role and three following roles from the matrices, convert the roles
back into notes for the current chord, choose MIDI pitches in the bass range,
and export the result for comparison with the uniform-random version.
