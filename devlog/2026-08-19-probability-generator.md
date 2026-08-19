# Probability-based bass generation - 2026-08-18

## Why I added a second generator

The uniform-random baseline only chooses chord tones, but it can jump between
distant octaves. The transition matrices now provide probabilities for
relative roles, so I used them to build a second generator without removing
the original baseline.

Keeping both versions makes it possible to compare one change at a time.

## What I built

I added `generate_probability_based_bass_line()` alongside the existing
`generate_uniform_random_bass_line()`.

For each bar, the new function:

1. selects the beat-1 role from the current chord type's starting distribution;
2. selects the next three roles from the beat-specific transition tables;
3. converts each role into a pitch class above the chord root;
4. places the first note near G2;
5. chooses the nearest in-range octave for every later note.

The function uses its own seeded random-number generator. The same input,
matrix, and seed therefore produce the same line without changing Python's
global random state.

The command-line example now runs both methods and saves separate MIDI files.
The original seed-42 baseline notes remain unchanged.

## Comparing the results

I generated both methods with the same ii-V-I progression:

```text
Dm7 | G7 | Cmaj7
```

I compared seeds 7, 42, and 2026. The table measures movement between adjacent
MIDI notes.

| Seed | Method      | Average movement | Largest movement |
| ---: | ----------- | ---------------: | ---------------: |
|    7 | Uniform     | 16.82 semitones  |     31 semitones |
|    7 | Probability |  2.73 semitones  |      6 semitones |
|   42 | Uniform     | 10.09 semitones  |     28 semitones |
|   42 | Probability |  2.09 semitones  |      5 semitones |
| 2026 | Uniform     |  8.55 semitones  |     28 semitones |
| 2026 | Probability |  2.18 semitones  |      4 semitones |

The probability-based results stayed in a much smaller register area and had
no jumps larger than seven semitones in these examples.

Seed 7 produced the clearest result. All three bars began on their roots, and
the last note of G7 moved down by one semitone into the Cmaj7 root.

Seed 2026 was smooth but less stable harmonically. Its Cmaj7 bar used the roles
`5, b6, 6, b6` and did not contain the root or third. This shows that short
melodic movement alone does not guarantee a clear chord sound.

## What improved

- Large octave jumps were greatly reduced.
- Fixed seeds still reproduce the same output.
- The two methods can be run from the same example without overwriting files.
- The selected roles can be printed beside their concrete MIDI pitches.

## What is still missing

The new generator follows the observed probabilities without adding later
musical rules. It can still:

- place a non-chord role on a strong beat;
- use several unstable roles in one bar;
- end on a note that does not sound resolved;
- ignore the root of the next chord when choosing beat 4.

These are useful limitations to keep because they show what the next rule-based
version needs to address.

## Next step

The next stage will compare more outputs and then add clear, explainable rules
for strong beats, repetition, large intervals, bar-to-bar movement, and final
resolution. Those rules will be added after the probability-based version is
kept as a separate comparison point.
