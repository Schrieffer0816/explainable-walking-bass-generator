"""Entry point for the Explainable Walking Bass Generator."""

import argparse
from datetime import datetime
import sys
from pathlib import Path
from typing import Sequence

from src.explainable_bass.chords import format_progression, parse_progression
from src.explainable_bass.generator import (
    ROLE_INTERVALS,
    generate_approach_and_resolution_bass_line,
    generate_probability_based_bass_line,
    generate_rule_scored_bass_line,
    generate_uniform_random_bass_line,
)
from src.explainable_bass.midi_export import export_bass_line_to_midi
from src.explainable_bass.pitch import chord_pitches_in_range, midi_to_note_name
from src.explainable_bass.rules import save_generation_trace


EXAMPLE_PROGRESSION = "Dm7 | G7 | Cmaj7"
EXAMPLE_SEED = 42


def build_argument_parser() -> argparse.ArgumentParser:
    """Build the small command-line interface for the demonstration."""
    parser = argparse.ArgumentParser(
        description="Generate and compare walking bass lines from a chord progression."
    )
    source_group = parser.add_mutually_exclusive_group()
    source_group.add_argument(
        "--progression",
        help='Bar-separated chords, for example "Dm7 | G7 | Cmaj7".',
    )
    source_group.add_argument(
        "--input",
        type=Path,
        help="Path to a UTF-8 text file containing one chord progression.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=EXAMPLE_SEED,
        help=f"Random seed for reproducible output (default: {EXAMPLE_SEED}).",
    )
    return parser


def load_progression_text(arguments: argparse.Namespace) -> str:
    """Load a direct progression, a one-line UTF-8 file, or the default demo."""
    if arguments.progression is not None:
        return arguments.progression
    if arguments.input is None:
        return EXAMPLE_PROGRESSION

    try:
        lines = arguments.input.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise ValueError(f"Could not read input file {arguments.input}: {error}") from error

    non_empty_lines = [line.strip() for line in lines if line.strip()]
    if not non_empty_lines:
        raise ValueError("Input file must contain one chord progression.")
    if len(non_empty_lines) != 1:
        raise ValueError("Input file must contain exactly one non-empty line.")
    return non_empty_lines[0]


def output_paths(
    seed: int,
    run_timestamp: str | None = None,
) -> dict[str, Path]:
    """Return paths inside one timestamped output directory for a run."""
    timestamp = run_timestamp or datetime.now().strftime("%Y%m%d_%H%M%S")
    output_directory = Path("outputs") / f"{timestamp}_seed_{seed}"
    return {
        "v0": output_directory / "v0_uniform_random.mid",
        "v1": output_directory / "v1_probability_based.mid",
        "v20": output_directory / "v2_0_rule_scored.mid",
        "v20_trace": output_directory / "v2_0_rule_scored_trace.json",
        "v21": output_directory / "v2_1_approach_and_resolution.mid",
        "v21_trace": output_directory / "v2_1_approach_and_resolution_trace.json",
    }


def create_run_output_paths(seed: int) -> dict[str, Path]:
    """Create a unique timestamp-and-seed directory and return its file paths."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    attempt = 1

    while True:
        directory_timestamp = (
            timestamp if attempt == 1 else f"{timestamp}_run_{attempt}"
        )
        paths = output_paths(seed, run_timestamp=directory_timestamp)
        try:
            paths["v0"].parent.mkdir(parents=True, exist_ok=False)
        except FileExistsError:
            attempt += 1
            continue
        return paths


def main(argv: Sequence[str] | None = None) -> int:
    """Run every generator version for one supplied or default progression."""
    # Tests and imported callers receive the default demo rather than the
    # surrounding process arguments. The executable entry point passes
    # ``sys.argv[1:]`` explicitly below.
    arguments = build_argument_parser().parse_args([] if argv is None else argv)
    try:
        progression = parse_progression(load_progression_text(arguments))
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    seed = arguments.seed
    paths = create_run_output_paths(seed)
    output_directory = paths["v0"].parent

    print("Explainable Walking Bass Generator")
    print(f"Progression: {format_progression(progression)}")
    print(f"Seed: {seed}")
    print(f"Output directory: {output_directory}")

    for bar_number, chord in enumerate(progression, start=1):
        print(f"\nBar {bar_number}: {chord.symbol}")
        print(f"  root: {chord.root}")
        print(f"  quality: {chord.quality}")
        print(f"  notes: {' '.join(chord.note_names)}")
        print(
            "  pitch classes: "
            + " ".join(str(pitch_class) for pitch_class in chord.pitch_classes)
        )
        playable_pitches = chord_pitches_in_range(chord)
        print(
            "  playable bass pitches: "
            + " ".join(midi_to_note_name(pitch) for pitch in playable_pitches)
        )

    bass_line = generate_uniform_random_bass_line(
        progression,
        seed=seed,
    )
    print(f"\nUniform-random bass line (V0, seed={seed}):")
    for bar_number, chord in enumerate(progression, start=1):
        bar = [note for note in bass_line if note.bar_number == bar_number]
        note_names = " ".join(midi_to_note_name(note.midi_note) for note in bar)
        print(f"  Bar {bar_number} {chord.symbol}: {note_names}")

    output_path = export_bass_line_to_midi(bass_line, paths["v0"])
    print(f"\nMIDI saved to: {output_path}")

    probability_line = generate_probability_based_bass_line(
        progression,
        seed=seed,
    )
    role_by_interval = {
        semitones: role for role, semitones in ROLE_INTERVALS.items()
    }
    print(f"\nProbability-based bass line (V1, seed={seed}):")
    for bar_number, chord in enumerate(progression, start=1):
        bar = [note for note in probability_line if note.bar_number == bar_number]
        note_names = " ".join(midi_to_note_name(note.midi_note) for note in bar)
        roles = " -> ".join(
            role_by_interval[(note.pitch_class - chord.root_pitch_class) % 12]
            for note in bar
        )
        print(f"  Bar {bar_number} {chord.symbol}: {note_names}")
        print(f"    roles: {roles}")

    probability_output_path = export_bass_line_to_midi(
        probability_line,
        paths["v1"],
    )
    print(f"\nProbability MIDI saved to: {probability_output_path}")

    rule_scored_line, decisions = generate_rule_scored_bass_line(
        progression,
        seed=seed,
    )
    print(f"\nRule-scored bass line (V2.0, seed={seed}):")
    for bar_number, chord in enumerate(progression, start=1):
        bar = [note for note in rule_scored_line if note.bar_number == bar_number]
        note_names = " ".join(midi_to_note_name(note.midi_note) for note in bar)
        bar_roles = " -> ".join(
            decision.selected_role for decision in decisions
            if decision.bar_number == bar_number
        )
        print(f"  Bar {bar_number} {chord.symbol}: {note_names}")
        print(f"    roles: {bar_roles}")

    rule_scored_output_path = export_bass_line_to_midi(rule_scored_line, paths["v20"])
    trace_output_path = save_generation_trace(decisions, paths["v20_trace"])
    print(f"\nRule-scored MIDI saved to: {rule_scored_output_path}")
    print(f"Decision trace saved to: {trace_output_path}")

    approach_line, approach_decisions = generate_approach_and_resolution_bass_line(
        progression,
        seed=seed,
    )
    print(f"\nRule-scored bass line (V2.1, seed={seed}):")
    for bar_number, chord in enumerate(progression, start=1):
        bar = [note for note in approach_line if note.bar_number == bar_number]
        note_names = " ".join(midi_to_note_name(note.midi_note) for note in bar)
        bar_roles = " -> ".join(
            decision.selected_role for decision in approach_decisions
            if decision.bar_number == bar_number
        )
        print(f"  Bar {bar_number} {chord.symbol}: {note_names}")
        print(f"    roles: {bar_roles}")

    approach_output_path = export_bass_line_to_midi(approach_line, paths["v21"])
    approach_trace_path = save_generation_trace(
        approach_decisions,
        paths["v21_trace"],
    )
    print(f"\nV2.1 MIDI saved to: {approach_output_path}")
    print(f"V2.1 decision trace saved to: {approach_trace_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
