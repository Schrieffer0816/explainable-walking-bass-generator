"""Inspect the local FiloBass note table."""

import csv
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path


# Find the project root from this script's location, so the script works even
# when it is started from another folder.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "FiloBass_v1.0.0"
    / "FiloBass ISMIR Publication"
    / "notebooks_and_scripts"
    / "note_data.csv"
)

# The first data-based version only studies these three common chord types.
SUPPORTED_CHORDS = ("m7", "7", "maj7")

# FiloBass offsets start at zero, so 0, 1, 2, and 3 mean beats 1, 2, 3, and 4.
EXPECTED_OFFSETS = [Fraction(0), Fraction(1), Fraction(2), Fraction(3)]

# FiloBass writes flats with a minus sign. For example, B- means B-flat.
NATURAL_PITCH_CLASSES = {
    "C": 0,
    "D": 2,
    "E": 4,
    "F": 5,
    "G": 7,
    "A": 9,
    "B": 11,
}
DEGREE_LABELS = {
    0: "R",
    1: "b9",
    2: "9",
    3: "b3",
    4: "3",
    5: "11",
    6: "b5",
    7: "5",
    8: "b13",
    9: "13",
    10: "b7",
    11: "7",
}


def pitch_class(note_name):
    """Convert C, F#, or B- into a number from 0 to 11."""
    if not note_name or note_name[0] not in NATURAL_PITCH_CLASSES:
        return None

    value = NATURAL_PITCH_CLASSES[note_name[0]]
    for accidental in note_name[1:]:
        if accidental == "#":
            value += 1
        elif accidental == "-":
            value -= 1
        else:
            return None
    return value % 12


def calculate_degree(chord_root, midi_note):
    """Calculate a note label from its chord root and MIDI pitch."""
    root = pitch_class(chord_root)
    if root is None or not midi_note:
        return None

    # Removing the octave lets the same calculation work in every register.
    note = int(midi_note) % 12
    distance = (note - root) % 12
    return DEGREE_LABELS[distance]


def exclusion_reason(rows):
    """Return why a bar is excluded, or None if the bar can be used."""
    notes = [row for row in rows if row["type"] == "Note"]
    rests = [row for row in rows if row["type"] == "Rest"]
    chord_ids = {row["chord_id"] for row in notes if row["chord_id"]}
    chord_kinds = {row["chord_kind"] for row in notes if row["chord_kind"]}

    # Return the first problem found. This keeps each excluded bar in one
    # category instead of counting the same bar several times.
    if len(chord_ids) != 1:
        return "not exactly one chord"
    if len(chord_kinds) != 1 or list(chord_kinds)[0] not in SUPPORTED_CHORDS:
        return "unsupported chord type"
    if rests:
        return "contains a rest"
    if len(notes) != 4:
        return "not exactly four notes"

    # Fraction reads both decimals such as 1.0 and values such as 1/3 exactly.
    durations = [Fraction(row["note_duration"]) for row in notes]
    offsets = sorted(Fraction(row["note_relative_offset"]) for row in notes)
    if any(duration != 1 for duration in durations):
        return "not all quarter notes"
    if offsets != EXPECTED_OFFSETS:
        return "not one note on each beat"
    return None


def inspect_rows(rows):
    """Return the counts used in the inspection report."""
    # A measure number is only unique inside one tune, so both values form the
    # grouping key.
    bars = defaultdict(list)
    for row in rows:
        key = (row["title"], row["measure_number"])
        bars[key].append(row)

    eligible = Counter()
    excluded = Counter()
    for bar_rows in bars.values():
        reason = exclusion_reason(bar_rows)
        if reason:
            excluded[reason] += 1
        else:
            eligible[bar_rows[0]["chord_kind"]] += 1

    # Check FiloBass's note_degree against our semitone-based calculation. The
    # source CSV is never changed.
    checked_labels = 0
    different_labels = 0
    for row in rows:
        if row["type"] != "Note":
            continue
        calculated = calculate_degree(row["chord_root"], row["note_midi"])
        if calculated is None:
            continue
        checked_labels += 1
        if calculated != row["note_degree"]:
            different_labels += 1

    return bars, eligible, excluded, checked_labels, different_labels


def main():
    if not CSV_PATH.is_file():
        print(f"FiloBass CSV was not found: {CSV_PATH}")
        print("Extract FiloBass v1.0.0 under data/raw first.")
        return 1

    # DictReader turns each CSV row into a dictionary keyed by the column names.
    with CSV_PATH.open(newline="", encoding="utf-8-sig") as csv_file:
        rows = list(csv.DictReader(csv_file))

    notes = [row for row in rows if row["type"] == "Note"]
    rests = [row for row in rows if row["type"] == "Rest"]
    bars, eligible, excluded, checked, different = inspect_rows(rows)
    chord_counts = Counter(row["chord_kind"] for row in notes if row["chord_kind"])

    print("=== FiloBass data inspection ===")
    print(f"Total rows: {len(rows)}")
    print(f"Note rows: {len(notes)}")
    print(f"Rest rows: {len(rests)}")
    print(f"Tunes: {len({row['title'] for row in rows})}")
    print(f"Players: {len({row['player'] for row in rows})}")
    print(f"Measure groups: {len(bars)}")

    print("\nSupported chord types (note rows):")
    for chord_kind in SUPPORTED_CHORDS:
        print(f"  {chord_kind}: {chord_counts[chord_kind]}")

    print("\nEligible simple bars:")
    for chord_kind in SUPPORTED_CHORDS:
        print(f"  {chord_kind}: {eligible[chord_kind]}")
    print(f"  total: {sum(eligible.values())}")

    print("\nExcluded bars (one main reason per bar):")
    for reason, count in excluded.most_common():
        print(f"  {reason}: {count}")

    difference_rate = 100 * different / checked
    print("\nDegree-label check:")
    print(f"  checked: {checked}")
    print(f"  different: {different} ({difference_rate:.3f}%)")
    print("  V1 will calculate labels from chord_root and note_midi.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
