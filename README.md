# Explainable Walking Bass Generator

A small Python music-technology project that generates four-quarter-note
walking bass lines from a chord progression. Its purpose is not to imitate a
full jazz performer. Instead, it compares increasingly informed, reproducible
generation methods and makes each decision inspectable.

## Research question

How does a simple probabilistic walking-bass generator change when harmonic
context, strong beats, voice leading, and transparent musical rules are added?

## What the project supports

- One chord per 4/4 bar; one quarter-note bass note per beat.
- Chord symbols: major, minor, dominant seventh, minor seventh, and major
  seventh. The probability-driven versions currently support `m7`, `7`, and
  `maj7`.
- Standard MIDI export using the General MIDI Acoustic Bass program.
- Reproducible output controlled by a random seed.
- Per-beat JSON traces for V2.0 and V2.1.

This first version does not yet support inversions, ninth chords, altered
chords, variable rhythms, or multiple chords in one bar.

## Generator versions

| Version | Method | Purpose |
|---|---|---|
| V0 | Uniform random chord-tone selection | Baseline: harmonically valid notes can still sound disconnected. |
| V1 | FiloBass role-transition probabilities, then nearest-octave placement | Learns relative note-role tendencies while keeping pitch movement smooth. |
| V2.0 | One weighted pool of concrete role-and-octave candidates | Tests explicit beat, register, repetition, and interval preferences. |
| V2.1 | Rule-scored role selection, then distance-weighted octave selection | Retains V2 rules while restoring smooth, stochastic octave placement. |

V2.1 also adds a soft chromatic-approach preference on non-final beat 4s and
a soft ending preference for the final chord root or fifth. The JSON trace
shows the candidate weights; a preference is not a hard compositional rule.

## Installation

Use Python 3.10 or later. Create a virtual environment if desired, then install
the project dependency:

```bash
python -m pip install -r requirements.txt
```

On systems that use `python3`:

```bash
python3 -m pip install -r requirements.txt
```

## Run the demo

Run the built-in ii-V-I example with seed 42:

```bash
python main.py
```

Provide a progression directly:

```bash
python main.py --progression "Dm7 | G7 | Cmaj7" --seed 7
```

Or read a UTF-8 text file containing exactly one non-empty progression line:

```bash
python main.py --input examples/ii_v_i.txt --seed 2026
```

Use `python3` in place of `python` when appropriate. Run `python main.py
--help` to see all options.

Each run creates a separate timestamp-and-seed directory under `outputs/` and
writes six local files inside it:

```text
outputs/<YYYYMMDD_HHMMSS>_seed_<seed>/
├── v0_uniform_random.mid
├── v1_probability_based.mid
├── v2_0_rule_scored.mid
├── v2_0_rule_scored_trace.json
├── v2_1_approach_and_resolution.mid
└── v2_1_approach_and_resolution_trace.json
```

`outputs/` is intentionally ignored by Git because it contains locally
generated results.

## Compare the versions

Run the fixed comparison experiment:

```bash
python scripts/compare_all_versions.py
```

It uses `Dm7 | G7 | Cmaj7` and seeds `7`, `42`, and `2026`, printing a compact
table and rewriting [examples/comparisons/v0_to_v21_comparison.json](examples/comparisons/v0_to_v21_comparison.json).
The report keeps complete note sequences and uses average movement, large-jump
rate, repeated-note rate, and first-beat-root rate as small diagnostic metrics.

In the current three-seed comparison, V2.0 exposes a failure mode of one-pool
sampling: it increases octave jumps. V2.1 addresses that failure by separating
role selection from octave placement. This is a diagnostic result, not a claim
that a small sample fully measures musical quality.

## FiloBass data method

V1 uses chord-relative role-transition probabilities calculated from 4,367
selected one-chord-per-bar FiloBass examples. A note is represented relative to
the current root, such as `root`, `b3`, `5`, or `b7`; the resulting patterns
can therefore be reused across chord roots.

The raw FiloBass files are local research inputs only and are excluded from
this repository. The repository keeps the data-processing scripts and the
derived transition matrix used by the generator.

## Project structure

```text
data/       Derived transition matrix; raw source data is ignored
devlog/     Dated development notes and iteration records
examples/   Small input examples and reproducible comparison output
outputs/    Locally generated MIDI and JSON traces, ignored by Git
scripts/    Data preparation and comparison utilities
src/        Chord parsing, generation, rules, MIDI export, and evaluation
tests/      Automated tests
```

## Verification

Run all tests with:

```bash
python -m unittest discover -s tests -v
```

The project is intentionally limited in scope so the transition probabilities,
musical constraints, outputs, and known limitations remain inspectable.

## Web interface

From the project directory, start the local server:

```bash
python web_app.py
```

Open [http://localhost:8765](http://localhost:8765) in your browser.

- Enter a progression or select a built-in example. The default is
  `Dm7 | G7 | Cmaj7`.
- Choose **Rule-guided role & octave sampling** (V2.1, the default) or
  **Random chord tones** (V0). V1 and V2.0 remain available through the
  command-line demo and comparison scripts.
- Set the tempo between 40 and 240 BPM. The default is 120 BPM.
- Use the default seed `42` for reproducible output, or clear the field to
  generate a new seed. The actual seed appears with the result.
- Click **Generate bass line**, then **Play**. Use **Pause** and **Resume**
  to control playback.
- Select a note to inspect its details. Rule-guided results also show
  selection factors and candidate weights for the role and octave stages.
  Expand **View raw data** to inspect the original record.
- Click **Download MIDI** to save the generated phrase. Playback and MIDI
  use the tempo captured at generation time; regenerate after changing BPM.

Browser playback uses local Upright Bass MP3 samples in
`assets/upright-bass/`, with no external runtime requests. Sample credits
and licenses are included in that folder. Downloaded MIDI files contain
note events and an instrument program, not the browser's sampled audio;
external players supply their own sounds.

Restart `web_app.py` after server changes and refresh the browser after
interface changes.
