"""Simple metrics for comparing generated bass lines."""

from __future__ import annotations

from collections import defaultdict
from typing import Sequence

from .chords import Chord
from .generator import BEATS_PER_BAR, BassNote


LARGE_JUMP_SEMITONES = 7


def evaluate_bass_line(
    bass_line: Sequence[BassNote],
    chords: Sequence[Chord],
) -> dict[str, int | float]:
    """Measure pitch movement and chord fit for one generated bass line."""
    if not chords:
        raise ValueError("Evaluation requires at least one chord.")

    expected_note_count = len(chords) * BEATS_PER_BAR
    if len(bass_line) != expected_note_count:
        raise ValueError(
            f"Expected {expected_note_count} notes for the chord progression."
        )

    notes_by_bar = defaultdict(list)
    for note in bass_line:
        notes_by_bar[note.bar_number].append(note)

    ordered_notes = []
    first_beat_root_count = 0
    chord_tone_count = 0

    for bar_number, chord in enumerate(chords, start=1):
        bar = sorted(notes_by_bar[bar_number], key=lambda note: note.beat)
        if [note.beat for note in bar] != list(range(1, BEATS_PER_BAR + 1)):
            raise ValueError(f"Bar {bar_number} does not contain beats 1 through 4.")

        ordered_notes.extend(bar)
        if bar[0].pitch_class == chord.root_pitch_class:
            first_beat_root_count += 1
        chord_tone_count += sum(
            note.pitch_class in chord.pitch_classes for note in bar
        )

    intervals = [
        abs(next_note.midi_note - note.midi_note)
        for note, next_note in zip(ordered_notes, ordered_notes[1:])
    ]
    interval_count = len(intervals)
    large_jump_count = sum(
        interval > LARGE_JUMP_SEMITONES for interval in intervals
    )
    repeated_note_count = sum(interval == 0 for interval in intervals)

    return {
        "note_count": len(ordered_notes),
        "average_abs_interval_semitones": round(sum(intervals) / interval_count, 3),
        "max_abs_interval_semitones": max(intervals),
        "large_jump_count": large_jump_count,
        "large_jump_rate": round(large_jump_count / interval_count, 3),
        "repeated_note_count": repeated_note_count,
        "repeated_note_rate": round(repeated_note_count / interval_count, 3),
        "first_beat_root_count": first_beat_root_count,
        "first_beat_root_rate": round(first_beat_root_count / len(chords), 3),
        "chord_tone_count": chord_tone_count,
        "chord_tone_rate": round(chord_tone_count / len(ordered_notes), 3),
    }
