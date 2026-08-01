"""Entry point for the Explainable Walking Bass Generator."""

from src.explainable_bass.chords import format_progression, parse_progression


EXAMPLE_PROGRESSION = "Dm7 | G7 | Cmaj7"


def main() -> None:
    progression = parse_progression(EXAMPLE_PROGRESSION)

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


if __name__ == "__main__":
    main()
