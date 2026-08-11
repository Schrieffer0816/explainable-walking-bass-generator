"""Bass-line generation algorithms, beginning with a uniform-random baseline."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Optional, Sequence

from .chords import Chord
from .pitch import BassRange, DEFAULT_BASS_RANGE, chord_pitches_in_range


BEATS_PER_BAR = 4
QUARTER_NOTE_BEATS = 1.0


@dataclass(frozen=True)
class BassNote:
    """One generated bass note and its position in the chord progression."""

    midi_note: int
    bar_number: int
    beat: int
    duration_beats: float
    chord_symbol: str

    @property
    def pitch_class(self) -> int:
        """Return the note without octave information as an integer from 0-11."""
        return self.midi_note % 12


def generate_uniform_random_bass_line(
    chords: Sequence[Chord],
    seed: Optional[int] = None,
    bass_range: BassRange = DEFAULT_BASS_RANGE,
) -> list[BassNote]:
    """Generate a uniform-random bass-line baseline.

    Every chord occupies one 4/4 bar. Each beat receives one quarter note drawn
    uniformly from every concrete MIDI chord tone inside ``bass_range``.

    This baseline intentionally has no first-beat root rule, voice-leading
    preference, repetition penalty, or approach-note logic. Its purpose is to
    demonstrate what remains unsolved when notes are harmonically valid but
    otherwise selected without musical context.
    """
    if not chords:
        raise ValueError("A bass line requires at least one chord.")

    # A local random-number generator makes seeded results reproducible without
    # changing Python's process-wide random state.
    rng = random.Random(seed)
    generated_notes: list[BassNote] = []

    for bar_number, chord in enumerate(chords, start=1):
        candidates = chord_pitches_in_range(chord, bass_range)
        if not candidates:
            raise ValueError(
                f"Chord {chord.symbol!r} has no notes inside the bass range."
            )

        for beat in range(1, BEATS_PER_BAR + 1):
            generated_notes.append(
                BassNote(
                    midi_note=rng.choice(candidates),
                    bar_number=bar_number,
                    beat=beat,
                    duration_beats=QUARTER_NOTE_BEATS,
                    chord_symbol=chord.symbol,
                )
            )

    return generated_notes
