"""Entry point for the Explainable Walking Bass Generator."""

import sys

from src.explainable_bass.chords import format_progression, parse_progression
from src.explainable_bass.pitch import chord_pitches_in_range, midi_to_note_name


EXAMPLE_PROGRESSION = "Dm7 | G7 | Cmaj7"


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

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
