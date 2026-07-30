"""Entry point for the Explainable Walking Bass Generator."""

from src.explainable_bass.chords import format_progression, parse_progression


EXAMPLE_PROGRESSION = "Dm7 | G7 | Cmaj7"


def main() -> None:
    progression = parse_progression(EXAMPLE_PROGRESSION)
    print("Explainable Walking Bass Generator")
    print("Initial setup is working.")
    print(f"Example progression: {format_progression(progression)}")
    print("Next milestone: generate one bass note per beat and export MIDI.")


if __name__ == "__main__":
    main()
