# Comparing V0 and V1 - 2026-08-20

## Why I added automatic evaluation

I had already listened to a few V0 and V1 MIDI files. To make the comparison
repeatable, I added a small evaluation module instead of relying only on a
personal listening impression.

## What I measured

For the same progression, `Dm7 | G7 | Cmaj7`, I generated both methods with
the same three seeds: 7, 42, and 2026.

The comparison measures:

- average movement between adjacent MIDI notes;
- largest movement between adjacent MIDI notes;
- rate of movements larger than seven semitones;
- rate of repeated adjacent notes;
- rate of bars that begin on their chord root;
- rate of notes that belong to the current chord.

The threshold of seven semitones is a simple definition of a large jump for
this first comparison. It is not a universal music-theory rule.

## Results

The generated JSON report is stored in `examples/comparisons/v0_v1_comparison.json`.

| Metric | V0 uniform | V1 probability |
| ------ | ---------: | -------------: |
| Average adjacent movement | 11.818 semitones | 2.333 semitones |
| Average largest movement | 29 semitones | 5 semitones |
| Large-jump rate | 60.6% | 0.0% |
| First-beat root rate | 0.0% | 77.8% |
| Chord-tone rate | 100.0% | 58.3% |

Across the three seeds, V1 produced much smaller adjacent movements than V0.
The largest V1 movement in these examples was six semitones, while V0 included
several jumps of more than two octaves.

V1 also began more bars on their roots. However, V0 had a 100% chord-tone rate
because it only chooses chord tones. V1 can choose passing or chromatic roles
from the FiloBass probabilities, so its chord-tone rate is lower.

This is an important trade-off: V1 improves register continuity, but it does
not yet guarantee that strong beats or final notes will sound stable.

## What I learned

The comparison shows that the probability matrix and nearest-octave choice
solve a clear problem in V0: random octave jumps. At the same time, the results
show why a probability model alone is not enough for a finished walking bass
line.

For example, seed 7 produced a relatively clear V1 line. Seed 2026 was smooth
but used several non-chord roles in the Cmaj7 bar. This gives a concrete reason
to add explicit musical rules in the next version.

## Next step

The next version will keep the V1 probabilities but add explainable rules for
strong beats, repeated notes, large intervals, connections to the next chord,
and final resolution.
