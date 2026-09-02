"""Create a reproducible V0, V1, V2.0 and V2.1 comparison report."""

from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.explainable_bass.chords import parse_progression
from src.explainable_bass.evaluation import evaluate_bass_line
from src.explainable_bass.generator import (
    generate_approach_and_resolution_bass_line,
    generate_probability_based_bass_line,
    generate_rule_scored_bass_line,
    generate_uniform_random_bass_line,
)
from src.explainable_bass.pitch import midi_to_note_name


EXAMPLE_PROGRESSION = "Dm7 | G7 | Cmaj7"
SEEDS = (7, 42, 2026)
OUTPUT_PATH = PROJECT_ROOT / "examples" / "comparisons" / "v0_to_v21_comparison.json"

GENERATORS = (
    ("v0_uniform_random", "V0 uniform", generate_uniform_random_bass_line),
    ("v1_probability_based", "V1 probability", generate_probability_based_bass_line),
    ("v20_rule_scored", "V2.0 rules", lambda chords, seed: generate_rule_scored_bass_line(chords, seed=seed)[0]),
    ("v21_two_stage", "V2.1 two-stage", lambda chords, seed: generate_approach_and_resolution_bass_line(chords, seed=seed)[0]),
)

AVERAGED_METRICS = (
    "average_abs_interval_semitones",
    "large_jump_rate",
    "repeated_note_rate",
    "first_beat_root_rate",
)


def line_record(bass_line, chords):
    """Return the reproducible notes and metrics for one generated line."""
    return {
        "midi_notes": [note.midi_note for note in bass_line],
        "note_names": [midi_to_note_name(note.midi_note) for note in bass_line],
        "metrics": evaluate_bass_line(bass_line, chords),
    }


def average_metrics(results, generator_key):
    """Average selected rate and movement metrics across the fixed seeds."""
    return {
        metric: round(
            sum(result[generator_key]["metrics"][metric] for result in results)
            / len(results),
            3,
        )
        for metric in AVERAGED_METRICS
    }


def build_comparison():
    """Generate each algorithm with exactly the same progression and seeds."""
    chords = parse_progression(EXAMPLE_PROGRESSION)
    results = []

    for seed in SEEDS:
        result = {"seed": seed}
        for key, _label, generate in GENERATORS:
            result[key] = line_record(generate(chords, seed), chords)
        results.append(result)

    return {
        "progression": EXAMPLE_PROGRESSION,
        "seeds": list(SEEDS),
        "algorithm_definitions": {
            "v0_uniform_random": "Uniformly sample a concrete current-chord tone.",
            "v1_probability_based": "Sample a FiloBass role, then choose its nearest octave.",
            "v20_rule_scored": "Sample concrete role-and-octave candidates in one weighted pool.",
            "v21_two_stage": "Sample a rule-scored role, then sample an octave with distance decay.",
        },
        "metric_definitions": {
            "large_jump_rate": "Adjacent movements greater than 7 semitones.",
            "first_beat_root_rate": "Bars beginning on the current chord root.",
        },
        "results": results,
        "average_metrics": {
            key: average_metrics(results, key) for key, _label, _generate in GENERATORS
        },
    }


def print_comparison(comparison):
    """Print a compact summary for checking beside the JSON report."""
    print("=== V0 to V2.1 comparison ===")
    print(f"Progression: {comparison['progression']}")
    print("seed | version        | avg jump | large | repeat | root beat 1")
    for result in comparison["results"]:
        for key, label, _generate in GENERATORS:
            metrics = result[key]["metrics"]
            print(
                f"{result['seed']:>4} | {label:<14} | "
                f"{metrics['average_abs_interval_semitones']:>8.3f} | "
                f"{metrics['large_jump_rate']:>5.1%} | "
                f"{metrics['repeated_note_rate']:>6.1%} | "
                f"{metrics['first_beat_root_rate']:>11.1%}"
            )


def main():
    comparison = build_comparison()
    OUTPUT_PATH.write_text(json.dumps(comparison, indent=2) + "\n", encoding="utf-8")
    print_comparison(comparison)
    print(f"\nSaved to: {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
