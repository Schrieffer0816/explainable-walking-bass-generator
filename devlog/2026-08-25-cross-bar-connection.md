# 2026-08-25 — Cross-bar connection and final resolution

## Goal

Extend V2.0 without replacing it. The new V2.1 version should make the end of
one bar aware of what follows, while retaining FiloBass probabilities and
weighted random sampling.

## V2.1 additions

- On beat 4 of a non-final bar, concrete notes one semitone above or below the
  next chord root receive an approach-note multiplier.
- On the final beat of the final bar, the current chord root receives the
  strongest resolution multiplier and its fifth receives a smaller one.
- These contexts are mutually exclusive: a final bar has no next-chord
  approach bonus.
- The decision trace records the next root, final-note flag, approach
  multiplier, and ending multiplier for every role candidate.
- Role selection and octave selection are now separate sampling stages. Once a
  role is selected, its octave candidates receive exponential distance decay,
  register weighting, and an exact-repeat penalty. This restores the smooth
  voice-leading tendency that V2.0 weakened by sampling every role-and-octave
  combination in one pool.

## Version boundary

V2.0 remains available as the one-pool, within-bar rule-scored generator. V2.1
is a directly comparable revision: it adds cross-bar context and restores a
separate, stochastic octave-placement stage rather than adding a new model.
