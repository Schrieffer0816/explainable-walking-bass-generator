# FiloBass data inspection - 2026-08-13

## Why I inspected the data

The uniform-random generator chooses every note independently. My next goal is
to use patterns from real jazz bass lines, so I first needed to check whether
FiloBass contains enough simple examples for this project.

## What I used

I downloaded FiloBass v1.0.0 from its official Zenodo page and kept it under
`data/raw/`, which is not committed to Git.

The dataset contains audio, MIDI, MusicXML, synchronization files, and analysis
files. For this step I mainly used `note_data.csv` because it already lists the
notes, their MIDI pitches, their positions, and the current chords.

I wrote `scripts/inspect_filobass.py`, and the script can repeat the same checks
whenever the local dataset is available.

## What I checked

The script reports:

- the number of rows, notes, rests, tunes, players, and measures;
- the amount of data for `m7`, `7`, and `maj7` chords;
- how many bars match the simple rhythm used by this project;
- one main reason for excluding each other bar;
- whether the supplied `note_degree` agrees with a calculation from the chord
  root and MIDI note.

For the first transition model, a selected bar must have one supported chord,
four quarter notes, one note on each beat, and no rests.

## Results

```text
Total rows: 53656
Note rows: 53382
Rest rows: 274
Tunes: 48
Players: 12
Measure groups: 12481
```

The simple-bar selection produced:

| Chord type | Selected bars |
| ---------- | ------------: |
| `m7`       |         1,613 |
| `7`        |         1,805 |
| `maj7`     |           949 |
| **Total**  |     **4,367** |

The main exclusion results were:

| Main reason                     |  Bars |
| ------------------------------- | ----: |
| More or fewer than one chord    | 3,663 |
| More or fewer than four notes   | 2,260 |
| Unsupported chord type          | 1,974 |
| Notes are not all quarter notes |   139 |
| Contains a rest                 |    78 |

Each excluded bar is counted once under its first matching reason. These bars
are not necessarily incorrect; they are simply more complex than the first
version of this project.

## A label difference I found

FiloBass includes a `note_degree` label such as `R`, `b3`, `5`, or `b7`. I
checked it by calculating the semitone distance between `chord_root` and
`note_midi`.

```text
Labels checked: 53072
Different labels: 433
Difference rate: 0.816%
```

Most labels agree. The differences mainly involve `b3` versus `9` and `b7`
versus `13`. These can depend on how a written musical interval is named. My
generator needs a consistent pitch-class value, so the next step will
recalculate the role from the chord root and MIDI pitch instead of copying
`note_degree` directly.

## What I learned

FiloBass contains enough simple examples for the first data-based version. The
4,367 selected bars cover all three chord types that I planned to use.

The inspection also showed why it is useful to check a dataset before building
a model. Even a well-prepared table may use a different definition from the one
needed by a new project.

## Next step

The next step is to turn each selected bar into a sequence of relative note
roles. I will then count:

- the first-note distribution for each chord type;
- transitions from beat 1 to 2, beat 2 to 3, and beat 3 to 4.

Those counts will be converted into probabilities for the first data-based bass
generator.
