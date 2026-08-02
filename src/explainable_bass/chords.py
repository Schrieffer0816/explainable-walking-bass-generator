"""Chord-symbol parsing helpers for the first project milestone."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence


CHORD_PATTERN = re.compile(r"^([A-G])([#b]?)(maj7|m7|7|m)?$")

SUPPORTED_ROOTS = {
    "C": 0,
    "C#": 1,
    "Db": 1,
    "D": 2,
    "Eb": 3,
    "E": 4,
    "F": 5,
    "F#": 6,
    "Gb": 6,
    "G": 7,
    "Ab": 8,
    "A": 9,
    "Bb": 10,
    "B": 11,
}

QUALITY_ALIASES = {
    "": "major",
    "m": "minor",
    "7": "dominant7",
    "m7": "minor7",
    "maj7": "major7",
}

# Each item is (scale degree, semitones above the root).
CHORD_FORMULAS = {
    "major": ((1, 0), (3, 4), (5, 7)),
    "minor": ((1, 0), (3, 3), (5, 7)),
    "dominant7": ((1, 0), (3, 4), (5, 7), (7, 10)),
    "minor7": ((1, 0), (3, 3), (5, 7), (7, 10)),
    "major7": ((1, 0), (3, 4), (5, 7), (7, 11)),
}

LETTER_ORDER = ("C", "D", "E", "F", "G", "A", "B")
NATURAL_PITCH_CLASSES = {
    "C": 0,
    "D": 2,
    "E": 4,
    "F": 5,
    "G": 7,
    "A": 9,
    "B": 11,
}


@dataclass(frozen=True)
class Chord:
    """A parsed chord symbol and the pitch information derived from it."""

    symbol: str
    root: str
    quality: str
    root_pitch_class: int
    pitch_classes: tuple[int, ...]
    note_names: tuple[str, ...]


def _accidental_for(target_pitch_class: int, natural_pitch_class: int) -> str:
    """Return the accidental needed to spell a target pitch on a given letter."""
    difference = (target_pitch_class - natural_pitch_class) % 12
    accidentals = {
        0: "",
        1: "#",
        2: "##",
        10: "bb",
        11: "b",
    }
    try:
        return accidentals[difference]
    except KeyError as error:
        raise ValueError("The chord requires an unsupported note spelling.") from error


def _spell_chord(
    root_letter: str,
    root_pitch_class: int,
    formula: tuple[tuple[int, int], ...],
) -> tuple[str, ...]:
    """Spell chord tones with the correct sequence of note letters."""
    root_index = LETTER_ORDER.index(root_letter)
    note_names = []

    for degree, semitones in formula:
        letter = LETTER_ORDER[(root_index + degree - 1) % len(LETTER_ORDER)]
        target_pitch_class = (root_pitch_class + semitones) % 12
        accidental = _accidental_for(
            target_pitch_class,
            NATURAL_PITCH_CLASSES[letter],
        )
        note_names.append(letter + accidental)

    return tuple(note_names)


def parse_chord(symbol: str) -> Chord:
    """Parse one supported chord symbol into structured pitch information."""
    normalized_symbol = symbol.strip()
    if not normalized_symbol:
        raise ValueError("A chord symbol cannot be empty.")

    match = CHORD_PATTERN.fullmatch(normalized_symbol)
    if match is None:
        raise ValueError(f"Unsupported chord symbol: {symbol!r}")

    root_letter, accidental, suffix = match.groups()
    root = root_letter + accidental
    if root not in SUPPORTED_ROOTS:
        raise ValueError(f"Unsupported chord root: {root}")

    quality = QUALITY_ALIASES[suffix or ""]
    formula = CHORD_FORMULAS[quality]
    root_pitch_class = SUPPORTED_ROOTS[root]
    pitch_classes = tuple(
        (root_pitch_class + semitones) % 12
        for _, semitones in formula
    )
    note_names = _spell_chord(root_letter, root_pitch_class, formula)

    return Chord(
        symbol=normalized_symbol,
        root=root,
        quality=quality,
        root_pitch_class=root_pitch_class,
        pitch_classes=pitch_classes,
        note_names=note_names,
    )


def parse_progression(text: str) -> list[Chord]:
    """Parse a bar-separated progression into structured chords."""
    if not text.strip():
        raise ValueError("A chord progression must contain at least one chord symbol.")

    symbols = [item.strip() for item in text.split("|")]
    for bar_number, symbol in enumerate(symbols, start=1):
        if not symbol:
            raise ValueError(
                f"Chord progression contains an empty bar at position {bar_number}."
            )

    return [parse_chord(symbol) for symbol in symbols]


def format_progression(chords: Sequence[Chord]) -> str:
    """Format parsed chord symbols consistently for command-line output."""
    return " | ".join(chord.symbol for chord in chords)
