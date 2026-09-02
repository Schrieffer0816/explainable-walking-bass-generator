"""Compare the uniform-random and probability-based bass generators."""

from __future__ import annotations

import json
import sys
from pathlib import Path


# Running a script from this folder does not automatically add the project root
# to Python's import path, so add it before importing from src/.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.explainable_bass.chords import parse_progression
from src.explainable_bass.evaluation import evaluate_bass_line
from src.explainable_bass.generator import (
    generate_probability_based_bass_line,
    generate_uniform_random_bass_line,
)
from src.explainable_bass.pitch import midi_to_note_name


EXAMPLE_PROGRESSION = "Dm7 | G7 | Cmaj7"
SEEDS = (7, 42, 2026)
OUTPUT_PATH = PROJECT_ROOT / "examples" / "comparisons" / "v0_v1_comparison.json"

METRIC_NAMES = (
    "average_abs_interval_semitones",
    "max_abs_interval_semitones",
    "large_jump_rate",
    "repeated_note_rate",
    "first_beat_root_rate",
    "chord_tone_rate",
)


def line_record(bass_line, chords):
    """Return MIDI notes, readable names, and evaluation metrics."""
    return {
        "midi_notes": [note.midi_note for note in bass_line],
        "note_names": [midi_to_note_name(note.midi_note) for note in bass_line],
        "metrics": evaluate_bass_line(bass_line, chords),
    }


def average_metrics(results, generator_name):
    """Calculate the average of selected metrics across all seeds."""
    return {
        metric: round(
            sum(result[generator_name]["metrics"][metric] for result in results)
            / len(results),
            3,
        )
        for metric in METRIC_NAMES
    }


def build_comparison():
    """Generate both methods with the same progression and fixed seeds."""
    chords = parse_progression(EXAMPLE_PROGRESSION)
    results = []

    for seed in SEEDS:
        uniform_line = generate_uniform_random_bass_line(chords, seed=seed)
        probability_line = generate_probability_based_bass_line(chords, seed=seed)
        results.append(
            {
                "seed": seed,
                "uniform_random": line_record(uniform_line, chords),
                "probability_based": line_record(probability_line, chords),
            }
        )

    return {
        "progression": EXAMPLE_PROGRESSION,
        "seeds": list(SEEDS),
        "metric_definitions": {
            "large_jump": "an adjacent movement greater than 7 semitones",
            "first_beat_root_rate": "bars beginning on the current chord root",
            "chord_tone_rate": "notes belonging to the current chord",
        },
        "results": results,
        "average_metrics": {
            "uniform_random": average_metrics(results, "uniform_random"),
            "probability_based": average_metrics(results, "probability_based"),
        },
    }


def print_comparison(comparison):
    """Print a compact table that can be checked beside the JSON file."""
    print("=== V0 and V1 comparison ===")
    print(f"Progression: {comparison['progression']}")
    print("seed | method      | avg jump | max jump | large | root beat 1 | chord tones")

    for result in comparison["results"]:
        for name, label in (
            ("uniform_random", "V0 uniform"),
            ("probability_based", "V1 probability"),
        ):
            metrics = result[name]["metrics"]
            print(
                f"{result['seed']:>4} | {label:<11} | "
                f"{metrics['average_abs_interval_semitones']:>8.3f} | "
                f"{metrics['max_abs_interval_semitones']:>8} | "
                f"{metrics['large_jump_rate']:>5.1%} | "
                f"{metrics['first_beat_root_rate']:>11.1%} | "
                f"{metrics['chord_tone_rate']:>11.1%}"
            )


def main():
    comparison = build_comparison()
    OUTPUT_PATH.write_text(json.dumps(comparison, indent=2) + "\n", encoding="utf-8")
    print_comparison(comparison)
    print(f"\nSaved to: {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
