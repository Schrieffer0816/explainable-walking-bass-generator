"""Build chord-role transition probabilities from FiloBass sequences."""

import csv
import json
from collections import Counter, defaultdict

from extract_filobass_sequences import ROLE_LABELS, extract_sequences
from inspect_filobass import CSV_PATH, PROJECT_ROOT, SUPPORTED_CHORDS


OUTPUT_PATH = PROJECT_ROOT / "data" / "transition_matrices.json"
BEAT_TRANSITIONS = (
    ("beat_1_to_2", 0, 1),
    ("beat_2_to_3", 1, 2),
    ("beat_3_to_4", 2, 3),
)


def role_sort_key(role):
    """Return a stable musical order for a relative role."""
    return list(ROLE_LABELS.values()).index(role)


def format_counts(counter):
    """Add probabilities to one set of observed role counts."""
    total = sum(counter.values())
    roles = {}
    for role in sorted(counter, key=role_sort_key):
        roles[role] = {
            "count": counter[role],
            "probability": round(counter[role] / total, 6),
        }
    return {"total": total, "roles": roles}


def build_transition_matrices(sequences):
    """Count starting roles and within-bar transitions by chord type."""
    starting_counts = {chord_type: Counter() for chord_type in SUPPORTED_CHORDS}
    transition_counts = {
        chord_type: {
            name: defaultdict(Counter) for name, _, _ in BEAT_TRANSITIONS
        }
        for chord_type in SUPPORTED_CHORDS
    }

    for sequence in sequences:
        chord_type = sequence["chord_type"]
        roles = sequence["roles"]
        starting_counts[chord_type][roles[0]] += 1

        for name, from_beat, to_beat in BEAT_TRANSITIONS:
            current_role = roles[from_beat]
            next_role = roles[to_beat]
            transition_counts[chord_type][name][current_role][next_role] += 1

    result = {
        "source": "FiloBass v1.0.0",
        "total_sequences": len(sequences),
        "role_order": list(ROLE_LABELS.values()),
        "selection": {
            "chord_types": list(SUPPORTED_CHORDS),
            "one_chord_per_bar": True,
            "notes_per_bar": 4,
            "quarter_notes_only": True,
            "one_note_on_each_beat": True,
            "rests_allowed": False,
        },
        "probability_definition": (
            "observed count divided by all observations from the same "
            "current role, beat transition, and chord type"
        ),
        "probability_precision": 6,
        "chord_types": {},
    }

    for chord_type in SUPPORTED_CHORDS:
        transitions = {}
        for name, _, _ in BEAT_TRANSITIONS:
            transitions[name] = {
                current_role: format_counts(next_counts)
                for current_role, next_counts in sorted(
                    transition_counts[chord_type][name].items(),
                    key=lambda item: role_sort_key(item[0]),
                )
            }

        result["chord_types"][chord_type] = {
            "sequence_count": sum(starting_counts[chord_type].values()),
            "starting_roles": format_counts(starting_counts[chord_type]),
            "transitions": transitions,
        }

    return result


def print_common_choices(matrices):
    """Print the most common starting role and transition for each chord type."""
    print("\nMost common choices:")
    for chord_type in SUPPORTED_CHORDS:
        chord_data = matrices["chord_types"][chord_type]
        starting_roles = chord_data["starting_roles"]["roles"]
        start_role, start_data = max(
            starting_roles.items(), key=lambda item: item[1]["count"]
        )
        print(
            f"  {chord_type} start: {start_role} "
            f"({start_data['count']}, {start_data['probability']:.3f})"
        )

        for name, _, _ in BEAT_TRANSITIONS:
            most_common = None
            for current_role, choices in chord_data["transitions"][name].items():
                for next_role, choice_data in choices["roles"].items():
                    candidate = (
                        choice_data["count"],
                        current_role,
                        next_role,
                        choice_data["probability"],
                    )
                    if most_common is None or candidate[0] > most_common[0]:
                        most_common = candidate

            count, current_role, next_role, probability = most_common
            print(
                f"    {name}: {current_role} -> {next_role} "
                f"({count}, {probability:.3f})"
            )


def main():
    if not CSV_PATH.is_file():
        print(f"FiloBass CSV was not found: {CSV_PATH}")
        print("Extract FiloBass v1.0.0 under data/raw first.")
        return 1

    with CSV_PATH.open(newline="", encoding="utf-8-sig") as csv_file:
        rows = list(csv.DictReader(csv_file))

    sequences = extract_sequences(rows)
    matrices = build_transition_matrices(sequences)

    with OUTPUT_PATH.open("w", encoding="utf-8") as output_file:
        json.dump(matrices, output_file, indent=2)
        output_file.write("\n")

    print("=== FiloBass transition matrices ===")
    print(f"Sequences used: {matrices['total_sequences']}")
    for chord_type in SUPPORTED_CHORDS:
        count = matrices["chord_types"][chord_type]["sequence_count"]
        print(f"  {chord_type}: {count}")
    print(f"Saved to: {OUTPUT_PATH}")
    print_common_choices(matrices)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
