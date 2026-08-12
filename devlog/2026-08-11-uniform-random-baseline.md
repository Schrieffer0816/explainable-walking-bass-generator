# Uniform-random baseline test - 2026-08-11

## What I tried

I wanted to find out whether choosing random notes from the current chord could
make a natural walking bass line.

I used the same progression and settings for three tests:

```text
Progression: Dm7 | G7 | Cmaj7
Time signature: 4/4
Rhythm: one quarter note per beat
Tempo: 120 BPM
Bass range: MIDI 28-60 (E1-C4)
```

The only change was the random seed. I used seeds 7, 42, and 2026. The MIDI
files are saved in `outputs/` for local listening and are not committed to Git.

## What I checked

I compared five simple measurements:

- how many bars start on the chord root;
- the average distance between adjacent notes;
- how often adjacent notes move more than seven semitones;
- how often the same note is repeated;
- the distance between the last note of one bar and the first note of the next.

## Seed 7

```text
Dm7:    A2 C2 C3 C4
G7:     F1 G1 F3 G1
Cmaj7:  G2 G3 E1 E3
```

| Check | Result |
|---|---:|
| Bars starting on the root | 0/3 |
| Average interval | 16.82 semitones |
| Large leaps | 10/11 (90.9%) |
| Repeated notes | 0/11 |
| Bar-boundary intervals | 31, 12 semitones |

Listening notes:

- Almost every pair of notes makes a large jump, so the line sounds broken.
- `C4 -> F1` jumps 31 semitones across the first bar line.
- Repeating C and G in different octaves does not make the line feel like it is
  walking.

## Seed 42

```text
Dm7:    C4 A1 F1 F2
G7:     D2 D2 B1 G1
Cmaj7:  B3 C4 E3 G1
```

| Check | Result |
|---|---:|
| Bars starting on the root | 0/3 |
| Average interval | 10.09 semitones |
| Large leaps | 5/11 (45.5%) |
| Repeated notes | 1/11 |
| Bar-boundary intervals | 3, 28 semitones |

Listening notes:

- The opening `C4 -> A1` is a very large downward jump.
- `F2 -> D2` connects the first two bars smoothly, but `G1 -> B3` makes another
  large jump at the next bar line.
- `D2 -> D2` repeats without adding a clear musical idea.

## Seed 2026

```text
Dm7:    A1 A2 F3 F3
G7:     B3 G1 D2 G3
Cmaj7:  G3 E3 B2 G3
```

| Check | Result |
|---|---:|
| Bars starting on the root | 0/3 |
| Average interval | 8.55 semitones |
| Large leaps | 5/11 (45.5%) |
| Repeated notes | 2/11 |
| Bar-boundary intervals | 6, 0 semitones |

Listening notes:

- This example is smoother around the bar lines than the other two.
- The G7 bar still contains large jumps, especially `B3 -> G1` and `D2 -> G3`.
- Repeating `G3` across the second bar line makes the chord change less clear.

## Combined result

| Check | Combined result |
|---|---:|
| Notes that belong to the current chord | 36/36 (100%) |
| Bars starting on the root | 0/9 (0%) |
| Average interval | 11.82 semitones |
| Large leaps | 20/33 (60.6%) |
| Repeated notes | 3/33 (9.1%) |

## What I learned

All generated notes belong to the correct chords, but the bass lines do not
sound smooth. Many adjacent notes are far apart, and none of the nine bars
starts on its root note.

This shows that choosing valid chord notes is not enough. The generator also
needs to consider the previous note, the beat position, and the next chord.

## Next step

The next version will use transition probabilities so that the choice of a new
note depends on the previous note. Later rules can also control the octave,
reduce large jumps, and make chord changes clearer.
