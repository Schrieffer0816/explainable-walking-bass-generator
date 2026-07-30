# Explainable Walking Bass Generator

An educational music-technology project that explores how a walking bass line
can be generated from a chord progression using transparent probability and
music-theory rules.

## Research question

How much can a simple probabilistic generator improve when it is guided by
explicit harmonic, rhythmic, range, and voice-leading constraints?

## First milestone

Read a short ii-V-I chord progression, generate one bass note per beat, and
export a Standard MIDI File that can be auditioned in a DAW.

## Project structure

```text
data/       Small, documented source examples and chord progressions
devlog/     Weekly development notes, tests, and reflections
examples/   Input and output examples for demonstrations
outputs/    Locally generated MIDI files (not committed)
src/        Generator, music-theory, MIDI, and evaluation code
tests/      Automated tests for musical rules and code behavior
```
