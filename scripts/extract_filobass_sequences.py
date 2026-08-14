"""Extract four-note chord-relative sequences from FiloBass."""

import csv
from collections import Counter, defaultdict
from fractions import Fraction

from inspect_filobass import (
    CSV_PATH,
    SUPPORTED_CHORDS,
    exclusion_reason,
    pitch_class,
)


# Each label describes a note's distance from the current chord root.
# Using relative labels lets Dm7, Em7, and other minor-seventh chords share data.
ROLE_LABELS = {
    0: "root",
    1: "b2",
    2: "2",
    3: "b3",
    4: "3",
    5: "4",
    6: "b5",
    7: "5",
    8: "b6",
    9: "6",
    10: "b7",
    11: "7",
}


def calculate_role(chord_root, midi_note):
    """Return a MIDI note's relative role above the chord root."""
    root = pitch_class(chord_root)
    note = int(midi_note) % 12
    distance = (note - root) % 12
    return ROLE_LABELS[distance]


def extract_sequences(rows):
    """Extract one four-role sequence from each eligible measure."""
    bars = defaultdict(list)
    for row in rows:
        key = (row["title"], row["measure_number"])
        bars[key].append(row)

    sequences = []
    for bar_rows in bars.values():
        if exclusion_reason(bar_rows) is not None:
            continue

        # The eligible bars contain one note at offsets 0, 1, 2, and 3.
        notes = sorted(
            (row for row in bar_rows if row["type"] == "Note"),
            key=lambda row: Fraction(row["note_relative_offset"]),
        )
        chord_root = notes[0]["chord_root"]
        chord_type = notes[0]["chord_kind"]

        sequences.append(
            {
                "chord": notes[0]["chord"],
                "chord_root": chord_root,
                "chord_type": chord_type,
                "notes": [row["note"] for row in notes],
                "midi_notes": [int(row["note_midi"]) for row in notes],
                "roles": [
                    calculate_role(chord_root, row["note_midi"]) for row in notes
                ],
            }
        )

    return sequences


def main():
    if not CSV_PATH.is_file():
        print(f"FiloBass CSV was not found: {CSV_PATH}")
        print("Extract FiloBass v1.0.0 under data/raw first.")
        return 1

    with CSV_PATH.open(newline="", encoding="utf-8-sig") as csv_file:
        rows = list(csv.DictReader(csv_file))

    sequences = extract_sequences(rows)
    chord_counts = Counter(sequence["chord_type"] for sequence in sequences)

    print("=== FiloBass chord-relative sequences ===")
    print(f"Extracted sequences: {len(sequences)}")
    for chord_type in SUPPORTED_CHORDS:
        print(f"  {chord_type}: {chord_counts[chord_type]}")

    print("\nOne example for each chord type:")
    for chord_type in SUPPORTED_CHORDS:
        example = next(
            sequence
            for sequence in sequences
            if sequence["chord_type"] == chord_type
        )
        print(f"  {example['chord']} ({chord_type})")
        print(f"    notes: {' -> '.join(example['notes'])}")
        print(f"    roles: {' -> '.join(example['roles'])}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
