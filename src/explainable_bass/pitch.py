"""Pitch and bass-range helpers used by the walking-bass generator.

The chord parser works with abstract pitch classes: for example, Dm7 contains
D, F, A and C, but it does not say which octave should be played. This module
bridges that gap by converting note names to MIDI numbers, expanding chord
tones across a playable bass range, and selecting concrete pitches.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from .chords import Chord


# A note name has no octave (for example F# or Bb); a pitch name does (F#2).
# Double accidentals are accepted because correctly spelled chords can contain
# names such as E# or B#, even when an enharmonic spelling also exists.
NOTE_NAME_PATTERN = re.compile(r"^([A-G])((?:#{1,2}|b{1,2})?)$")
PITCH_PATTERN = re.compile(r"^([A-G](?:#{1,2}|b{1,2})?)(-?\d+)$")

# Pitch classes represent the twelve notes of an octave as integers 0-11.
# Octave information is deliberately absent here: every C maps to 0.
NATURAL_PITCH_CLASSES = {
    "C": 0,
    "D": 2,
    "E": 4,
    "F": 5,
    "G": 7,
    "A": 9,
    "B": 11,
}

# MIDI pitch names are rendered with sharps for one stable, unambiguous output.
SHARP_PITCH_CLASS_NAMES = (
    "C",
    "C#",
    "D",
    "D#",
    "E",
    "F",
    "F#",
    "G",
    "G#",
    "A",
    "A#",
    "B",
)

MIDI_MIN = 0
MIDI_MAX = 127


def _validate_midi(midi_note: int) -> None:
    if isinstance(midi_note, bool) or not isinstance(midi_note, int):
        raise TypeError("A MIDI note must be an integer.")
    if not MIDI_MIN <= midi_note <= MIDI_MAX:
        raise ValueError("A MIDI note must be between 0 and 127.")


def _validate_pitch_class(pitch_class: int) -> None:
    if isinstance(pitch_class, bool) or not isinstance(pitch_class, int):
        raise TypeError("A pitch class must be an integer.")
    if not 0 <= pitch_class <= 11:
        raise ValueError("A pitch class must be between 0 and 11.")


@dataclass(frozen=True)
class BassRange:
    """Absolute and preferred MIDI ranges for generated bass notes.

    ``low`` and ``high`` are hard limits. The generator must never emit notes
    outside them. The preferred range is a smaller comfort zone that can be
    used as a tie-breaker or, in later versions, as a probability bonus.
    """

    low: int
    high: int
    preferred_low: int
    preferred_high: int

    def __post_init__(self) -> None:
        # A frozen dataclass is still validated immediately after construction.
        for value in (self.low, self.high, self.preferred_low, self.preferred_high):
            _validate_midi(value)

        if self.low > self.high:
            raise ValueError("The bass range low note cannot exceed its high note.")
        if not self.low <= self.preferred_low <= self.preferred_high <= self.high:
            raise ValueError("The preferred range must lie inside the absolute range.")

    def contains(self, midi_note: int) -> bool:
        """Return whether a MIDI note lies in the absolute range."""
        _validate_midi(midi_note)
        return self.low <= midi_note <= self.high

    def is_preferred(self, midi_note: int) -> bool:
        """Return whether a MIDI note lies in the preferred range."""
        _validate_midi(midi_note)
        return self.preferred_low <= midi_note <= self.preferred_high


# E1-C4 is deliberately wider than the usual activity area so that the line
# can occasionally move up or down without leaving the configured instrument.
# E2-C3 is the initial comfort zone; these values can be tuned after listening.
DEFAULT_BASS_RANGE = BassRange(
    low=28,
    high=60,
    preferred_low=40,
    preferred_high=48,
)


def note_name_to_pitch_class(note_name: str) -> int:
    """Convert a note name such as C, F# or Bb to a pitch class (0-11)."""
    normalized_name = note_name.strip()
    match = NOTE_NAME_PATTERN.fullmatch(normalized_name)
    if match is None:
        raise ValueError(f"Invalid note name: {note_name!r}")

    letter, accidentals = match.groups()
    # Each sharp raises the natural note by one semitone; each flat lowers it.
    # Modulo 12 removes octave information and keeps the result in 0-11.
    accidental_offset = accidentals.count("#") - accidentals.count("b")
    return (NATURAL_PITCH_CLASSES[letter] + accidental_offset) % 12


def note_name_to_midi(note_name: str) -> int:
    """Convert scientific pitch notation such as D2 to a MIDI note number."""
    normalized_name = note_name.strip()
    match = PITCH_PATTERN.fullmatch(normalized_name)
    if match is None:
        raise ValueError(f"Invalid pitch name: {note_name!r}")

    pitch_name, octave_text = match.groups()
    pitch_match = NOTE_NAME_PATTERN.fullmatch(pitch_name)
    if pitch_match is None:  # Kept explicit for type checkers and future regex changes.
        raise ValueError(f"Invalid pitch name: {note_name!r}")

    letter, accidentals = pitch_match.groups()
    accidental_offset = accidentals.count("#") - accidentals.count("b")

    # Scientific pitch notation assigns MIDI 0 to C-1, hence ``octave + 1``.
    # Apply the accidental after adding the octave so boundary spellings remain
    # correct: B#3 becomes C4 (60), while Cb4 becomes B3 (59).
    midi_note = (
        12 * (int(octave_text) + 1)
        + NATURAL_PITCH_CLASSES[letter]
        + accidental_offset
    )
    _validate_midi(midi_note)
    return midi_note


def midi_to_note_name(midi_note: int) -> str:
    """Convert a MIDI note number to scientific pitch notation using sharps."""
    _validate_midi(midi_note)
    # Remainder identifies the note within the octave; integer division finds
    # the octave itself. MIDI octave numbering is offset by one from division.
    pitch_class = midi_note % 12
    octave = midi_note // 12 - 1
    return f"{SHARP_PITCH_CLASS_NAMES[pitch_class]}{octave}"


def pitches_in_range(pitch_class: int, low: int, high: int) -> tuple[int, ...]:
    """Return every occurrence of a pitch class inside an inclusive MIDI range."""
    _validate_pitch_class(pitch_class)
    _validate_midi(low)
    _validate_midi(high)
    if low > high:
        raise ValueError("The low MIDI note cannot exceed the high MIDI note.")

    # The same pitch class reappears every 12 MIDI notes (one octave).
    return tuple(
        midi_note
        for midi_note in range(low, high + 1)
        if midi_note % 12 == pitch_class
    )


def pitch_classes_in_range(
    pitch_classes: Iterable[int],
    low: int,
    high: int,
) -> tuple[int, ...]:
    """Expand multiple pitch classes into sorted, unique MIDI candidates."""
    # A set removes duplicates if the input repeats a pitch class. Sorting puts
    # the resulting notes in ascending pitch order for generation and display.
    candidates = {
        midi_note
        for pitch_class in pitch_classes
        for midi_note in pitches_in_range(pitch_class, low, high)
    }
    return tuple(sorted(candidates))


def chord_pitches_in_range(
    chord: Chord,
    bass_range: BassRange = DEFAULT_BASS_RANGE,
) -> tuple[int, ...]:
    """Return all playable MIDI realizations of a chord in a bass range."""
    return pitch_classes_in_range(
        chord.pitch_classes,
        bass_range.low,
        bass_range.high,
    )


def choose_nearest_pitch(
    pitch_class: int,
    previous_midi: int,
    bass_range: BassRange = DEFAULT_BASS_RANGE,
) -> int:
    """Choose the nearest in-range realization of a pitch class.

    The preferred range is used only to resolve equal-distance candidates. This
    keeps the function deterministic without yet introducing musical weights.
    """
    _validate_midi(previous_midi)
    candidates = pitches_in_range(pitch_class, bass_range.low, bass_range.high)
    if not candidates:
        raise ValueError("The requested pitch class does not occur in the bass range.")

    preferred_center = (bass_range.preferred_low + bass_range.preferred_high) / 2

    # ``min`` compares the tuple fields from left to right:
    # 1. smallest melodic movement from the preceding note;
    # 2. preferred-range note when two candidates are equally close;
    # 3. note nearest the centre of that preferred range;
    # 4. lower note as the final deterministic tie-breaker.
    return min(
        candidates,
        key=lambda candidate: (
            abs(candidate - previous_midi),
            not bass_range.is_preferred(candidate),
            abs(candidate - preferred_center),
            candidate,
        ),
    )
