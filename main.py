"""Entry point for the Explainable Walking Bass Generator."""

import sys
from pathlib import Path

from src.explainable_bass.chords import format_progression, parse_progression
from src.explainable_bass.generator import generate_uniform_random_bass_line
from src.explainable_bass.midi_export import export_bass_line_to_midi
from src.explainable_bass.pitch import chord_pitches_in_range, midi_to_note_name


EXAMPLE_PROGRESSION = "Dm7 | G7 | Cmaj7"
EXAMPLE_SEED = 42
EXAMPLE_OUTPUT = Path("outputs") / "uniform_random_seed_42.mid"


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

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
