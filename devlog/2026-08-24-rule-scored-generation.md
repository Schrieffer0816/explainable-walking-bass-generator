# 2026-08-24 — Rule-scored V2 generation

## Goal

Extend the FiloBass probability-based generator without replacing its
stochastic, data-driven character. The result should remain inspectable: a
reader can see the base probability and every musical preference that affected
each note choice.

## What changed

- Added a V2 generator that samples concrete MIDI pitches rather than first
  choosing a role and then deterministically placing its octave.
- Preserved each role's FiloBass probability by dividing it evenly among that
  role's valid octave realizations before applying rules.
- Added soft multipliers for a root on beat 1, the E2–C3 preferred register,
  exact-note repetition, and jumps greater than five or seven semitones.
- Kept weighted random sampling: V2 is influenced by the rules but is not a
  fixed rule-only composer.
- Added a JSON decision trace with every candidate's base probability,
  multipliers, and final sampling weight.

## Boundary of this iteration

V2 does not yet look ahead to the next chord. Beat-4 chromatic approach notes
and final-bar resolution will be introduced separately, so their effect can be
tested and explained independently.
