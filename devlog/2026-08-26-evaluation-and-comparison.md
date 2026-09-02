# 2026-08-26 — Evaluation and four-version comparison

## Goal

Move from individual listening examples to a small reproducible comparison of
V0, V1, V2.0, and V2.1. The comparison uses one ii-V-I progression and the
same three random seeds for every version.

## Evaluation focus

The comparison focuses on the measurements that explain the observed V2.0 to
V2.1 revision: average melodic movement, large-jump rate, repeated-note rate,
and first-beat-root rate. These are small diagnostics, not a complete measure
of musical quality.

V2.1's approach and ending rules remain visible in its per-beat trace. They
are better explained through a concrete generated example than through a
percentage calculated from only two bar boundaries and one final note.

## Reproducible report

`scripts/compare_all_versions.py` writes
`examples/comparisons/v0_to_v21_comparison.json`. It keeps complete note sequences and
per-seed metrics, plus averages for seeds 7, 42, and 2026. This is intentionally
a small diagnostic sample, not a claim of statistical evaluation on a large
test corpus.

## Observations from seeds 7, 42, and 2026

- V0 has an average adjacent movement of 11.818 semitones and a 60.6% large-
  jump rate. It begins on a chord root in none of the nine generated bars.
- V1 has a 2.333-semitone average movement and no large jumps. Its nearest-
  octave placement is the main reason its lines remain smooth.
- V2.0 begins every bar on a root in this sample, but its one-pool sampling
  raises the large-jump rate to 42.4%.
- V2.1 lowers that large-jump rate to 3.0% while retaining an 88.9% first-beat
  root rate. This supports the two-stage octave-placement revision.

The report does not claim that V2.1 is automatically more musical in every
respect. In particular, its soft approach and ending preferences may not be
selected in a given run; the trace makes that limitation inspectable.
