"""Entry point for the Explainable Walking Bass Generator."""

import sys
from pathlib import Path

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
EXAMPLE_OUTPUT = Path("outputs") / f"uniform_random_seed_{EXAMPLE_SEED}.mid"
PROBABILITY_OUTPUT = Path("outputs") / f"probability_based_seed_{EXAMPLE_SEED}.mid"
RULE_SCORED_OUTPUT = Path("outputs") / f"rule_scored_seed_{EXAMPLE_SEED}.mid"
RULE_TRACE_OUTPUT = Path("outputs") / f"rule_scored_seed_{EXAMPLE_SEED}_trace.json"
APPROACH_OUTPUT = Path("outputs") / f"rule_scored_approach_seed_{EXAMPLE_SEED}.mid"
APPROACH_TRACE_OUTPUT = (
    Path("outputs") / f"rule_scored_approach_seed_{EXAMPLE_SEED}_trace.json"
)


def main() -> int:
    try:
        progression = parse_progression(EXAMPLE_PROGRESSION)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print("Explainable Walking Bass Generator")
    print(f"Progression: {format_progression(progression)}")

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
        seed=EXAMPLE_SEED,
    )
    print(f"\nUniform-random bass line (seed={EXAMPLE_SEED}):")
    for bar_number, chord in enumerate(progression, start=1):
        bar = [note for note in bass_line if note.bar_number == bar_number]
        note_names = " ".join(midi_to_note_name(note.midi_note) for note in bar)
        print(f"  Bar {bar_number} {chord.symbol}: {note_names}")

    output_path = export_bass_line_to_midi(bass_line, EXAMPLE_OUTPUT)
    print(f"\nMIDI saved to: {output_path}")

    probability_line = generate_probability_based_bass_line(
        progression,
        seed=EXAMPLE_SEED,
    )
    role_by_interval = {
        semitones: role for role, semitones in ROLE_INTERVALS.items()
    }
    print(f"\nProbability-based bass line (seed={EXAMPLE_SEED}):")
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
        PROBABILITY_OUTPUT,
    )
    print(f"\nProbability MIDI saved to: {probability_output_path}")

    rule_scored_line, decisions = generate_rule_scored_bass_line(
        progression,
        seed=EXAMPLE_SEED,
    )
    print(f"\nRule-scored bass line (V2, seed={EXAMPLE_SEED}):")
    for bar_number, chord in enumerate(progression, start=1):
        bar = [note for note in rule_scored_line if note.bar_number == bar_number]
        note_names = " ".join(midi_to_note_name(note.midi_note) for note in bar)
        bar_roles = " -> ".join(
            decision.selected_role for decision in decisions
            if decision.bar_number == bar_number
        )
        print(f"  Bar {bar_number} {chord.symbol}: {note_names}")
        print(f"    roles: {bar_roles}")

    rule_scored_output_path = export_bass_line_to_midi(rule_scored_line, RULE_SCORED_OUTPUT)
    trace_output_path = save_generation_trace(decisions, RULE_TRACE_OUTPUT)
    print(f"\nRule-scored MIDI saved to: {rule_scored_output_path}")
    print(f"Decision trace saved to: {trace_output_path}")

    approach_line, approach_decisions = generate_approach_and_resolution_bass_line(
        progression,
        seed=EXAMPLE_SEED,
    )
    print(f"\nRule-scored bass line (V2.1, seed={EXAMPLE_SEED}):")
    for bar_number, chord in enumerate(progression, start=1):
        bar = [note for note in approach_line if note.bar_number == bar_number]
        note_names = " ".join(midi_to_note_name(note.midi_note) for note in bar)
        bar_roles = " -> ".join(
            decision.selected_role for decision in approach_decisions
            if decision.bar_number == bar_number
        )
        print(f"  Bar {bar_number} {chord.symbol}: {note_names}")
        print(f"    roles: {bar_roles}")

    approach_output_path = export_bass_line_to_midi(approach_line, APPROACH_OUTPUT)
    approach_trace_path = save_generation_trace(
        approach_decisions,
        APPROACH_TRACE_OUTPUT,
    )
    print(f"\nV2.1 MIDI saved to: {approach_output_path}")
    print(f"V2.1 decision trace saved to: {approach_trace_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
