# FiloBass sequence extraction - 2026-08-14

## Why I extracted relative sequences

The notes in FiloBass are stored as actual pitches. If I counted transitions
such as D to F directly, the result would only describe one key. I want the
same pattern to work for chords with different roots, so I changed each note
into a distance from the current chord root.

For example:

```text
Dm7 notes: D F A C
Roles:     root b3 5 b7
```

A Gm7 bar with G, B-flat, D, and F has the same role sequence. This means the
two bars can be studied together even though their actual notes are different.

## What I built

I added `scripts/extract_filobass_sequences.py`. It:

- reads the local `note_data.csv` file;
- uses the selection rules from the inspection script;
- sorts each bar by note position;
- calculates each note's semitone distance from the chord root;
- creates one four-role sequence for each selected bar;
- prints one example for each supported chord type.

I used twelve possible role labels:

```text
root, b2, 2, b3, 3, 4, b5, 5, b6, 6, b7, 7
```

Keeping all twelve positions is useful because a walking bass line may contain
both chord tones and passing notes.

## Results

The extraction produced the same number of usable bars as the earlier data
inspection:

| Chord type | Extracted sequences |
| ---------- | ------------------: |
| `m7`       |               1,613 |
| `7`        |               1,805 |
| `maj7`     |                 949 |
| **Total**  |           **4,367** |

Every extracted item contains four notes and four matching relative roles.
The script keeps these sequences in memory instead of writing a copy of the
full derived dataset into the repository.

## What I learned

Using relative roles makes the data reusable across keys. It also separates
two different decisions that the generator will need to make later:

1. choose a relative role from the data-based probabilities;
2. choose a suitable octave for the actual MIDI note.

The current script only performs the first data-conversion step. It does not
yet decide which note should be played or whether the result sounds smooth.

## Next step

The next step is to count the starting roles and the three transitions inside
each bar:

```text
starting role
beat 1 -> beat 2
beat 2 -> beat 3
beat 3 -> beat 4
```

I will keep `m7`, `7`, and `maj7` separate and save both the observed counts
and the calculated probabilities.
