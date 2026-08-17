# Local FiloBass data

This project uses FiloBass v1.0.0 to study note choices in recorded jazz bass
lines. FiloBass accompanies the ISMIR 2023 paper _FiloBass: A Dataset and
Corpus Based Study of Jazz Basslines_ by Xavier Riley and Simon Dixon.

Official links:

- [FiloBass dataset on Zenodo](https://doi.org/10.5281/zenodo.10069709)
- [FiloBass companion website](https://aim-qmul.github.io/FiloBass/)
- [FiloBass paper](https://arxiv.org/abs/2311.02023)

## Local setup

Download `FiloBass_v1.0.0.zip` from the official Zenodo page and extract it to:

```text
data/
└── raw/
    └── FiloBass_v1.0.0/
        └── FiloBass ISMIR Publication/
```

The inspection script expects this file:

```text
data/raw/FiloBass_v1.0.0/FiloBass ISMIR Publication/
└── notebooks_and_scripts/note_data.csv
```

The whole `data/raw/` directory is ignored by Git. The audio, MIDI, MusicXML,
JSON, and CSV source files must remain local and must not be committed to this
repository.

## Data used in this project

The first analysis mainly uses `note_data.csv`. It contains one row for each
note or rest, with information such as:

- tune and player;
- MIDI note number;
- note position and duration;
- measure number;
- chord symbol, root, and type.

MIDI and MusicXML files may be used to check a few examples, but the first
transition model does not need to read the audio files.

## Run the inspection

From the project root, run:

```bash
python scripts/inspect_filobass.py
```

On a system where Python is started with `python3`, use:

```bash
python3 scripts/inspect_filobass.py
```

It reports the size of the table, counts the main chord types, finds simple
four-beat bars, and checks the supplied `note_degree` labels against a
semitone-based calculation.

## Extract relative note sequences

After inspecting the data, run:

```bash
python scripts/extract_filobass_sequences.py
```

Or, on a system where Python is started with `python3`:

```bash
python3 scripts/extract_filobass_sequences.py
```

The script applies the same selection rules, orders the four notes by beat,
and describes each note by its distance from the chord root. For example:

```text
Dm7: D F A C
     root b3 5 b7
```

The twelve possible relative labels are:

```text
root, b2, 2, b3, 3, 4, b5, 5, b6, 6, b7, 7
```

Relative labels allow the project to study chords of the same type together.
For example, a pattern learned from Dm7 can also describe the same interval
pattern over Gm7. The script prints the number of extracted sequences and one
example for each supported chord type. It does not copy the full dataset into
the repository.

## Current selection

The first version keeps bars that meet all of these conditions:

- one chord in the bar;
- chord type `m7`, `7`, or `maj7`;
- four notes and no rests;
- one quarter note on each of the four beats.

The local v1.0.0 data produces:

| Chord type | Selected bars |
| ---------- | ------------: |
| `m7`       |         1,613 |
| `7`        |         1,805 |
| `maj7`     |           949 |
| **Total**  |     **4,367** |

The extraction script converts all 4,367 selected bars into four-role
sequences. These sequences will be used to build the first
transition-probability model.

## Build the transition matrices

Run the matrix-building script from the project root:

```bash
python scripts/build_transition_matrices.py
```

Or use `python3` when that is the Python command on the system:

```bash
python3 scripts/build_transition_matrices.py
```

The script reads the extracted sequences and writes the aggregated result to:

```text
data/transition_matrices.json
```

The JSON contains separate results for `m7`, `7`, and `maj7`. For each chord
type, it stores:

- the first-beat role counts and probabilities;
- transitions from beat 1 to 2;
- transitions from beat 2 to 3;
- transitions from beat 3 to 4.

A transition entry looks like this:

```json
"2": {
  "count": 454,
  "probability": 0.380235
}
```

In the `m7` beat-1-to-beat-2 table, this means that 454 of the 1,194 bars
starting on `root` moved to role `2` on beat 2. The conditional probability is
therefore about 38.0%.

The JSON also records the data version, selection rules, number of sequences,
role order, and probability definition. It contains aggregated counts rather
than tune names or individual FiloBass bars.

The current matrices only describe transitions inside one bar. They do not yet
include transitions between bars, octave selection, probability smoothing, or
the musical rules planned for the later rule-based version.
