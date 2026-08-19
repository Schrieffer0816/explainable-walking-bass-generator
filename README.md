# Explainable Walking Bass Generator

A Python project for generating walking bass lines from chord progressions.

## Research question

How much can a simple probabilistic generator improve when it is guided by
explicit harmonic, rhythmic, range, and voice-leading constraints?

## First milestone

Read a short ii-V-I chord progression, generate one bass note per beat, and
export a Standard MIDI File that can be auditioned in a DAW.

## Current generators

The project currently keeps two generation methods so their results can be
compared.

### Uniform-random baseline

The baseline chooses every note uniformly from the current chord tones inside
the configured bass range. It guarantees that each note belongs to the chord,
but it does not control octave jumps or emphasize the root on beat 1.

### Probability-based generator

The second generator uses role-transition probabilities calculated from 4,367
selected FiloBass bars. It chooses roles such as `root`, `b3`, and `5`, then
places the first pitch near G2 and each later pitch near the preceding note.

This version currently supports:

```text
m7, 7, maj7
```

It only models transitions inside one bar. Rules for bar-to-bar targets,
strong beats, repeated notes, and endings are planned for a later version.

## Run the example

Create and activate a virtual environment, install the dependency, and run:

```bash
python -m pip install -r requirements.txt
python main.py
```

On a system where Python is started with `python3`, use:

```bash
python3 -m pip install -r requirements.txt
python3 main.py
```

The example uses `Dm7 | G7 | Cmaj7` and writes two local MIDI files:

```text
outputs/uniform_random_seed_42.mid
outputs/probability_based_seed_42.mid
```

Change `EXAMPLE_SEED` in `main.py` to reproduce another pair. The seed number
is added to both output filenames automatically. Files under `outputs/` are
ignored by Git.

## Project structure

```text
data/       Small, documented source examples and chord progressions
devlog/     Weekly development notes, tests, and reflections
examples/   Input and output examples for demonstrations
outputs/    Locally generated MIDI files (not committed)
src/        Generator, music-theory, MIDI, and evaluation code
tests/      Automated tests for musical rules and code behavior
```
