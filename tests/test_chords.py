"""Tests for supported chord-symbol parsing."""

import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

import main as app
from src.explainable_bass.chords import (
    Chord,
    format_progression,
    parse_chord,
    parse_progression,
)


class ChordParsingTests(unittest.TestCase):
    def test_parse_supported_chord_types(self) -> None:
        examples = {
            "C": ("major", ("C", "E", "G"), (0, 4, 7)),
            "Cm": ("minor", ("C", "Eb", "G"), (0, 3, 7)),
            "C7": ("dominant7", ("C", "E", "G", "Bb"), (0, 4, 7, 10)),
            "Dm7": ("minor7", ("D", "F", "A", "C"), (2, 5, 9, 0)),
            "Cmaj7": ("major7", ("C", "E", "G", "B"), (0, 4, 7, 11)),
        }

        for symbol, expected in examples.items():
            with self.subTest(symbol=symbol):
                chord = parse_chord(symbol)
                quality, note_names, pitch_classes = expected
                self.assertEqual(chord.quality, quality)
                self.assertEqual(chord.note_names, note_names)
                self.assertEqual(chord.pitch_classes, pitch_classes)

    def test_parse_sharp_and_flat_roots(self) -> None:
        sharp_chord = parse_chord("F#m7")
        flat_chord = parse_chord("Bb7")

        self.assertEqual(sharp_chord.note_names, ("F#", "A", "C#", "E"))
        self.assertEqual(sharp_chord.pitch_classes, (6, 9, 1, 4))
        self.assertEqual(flat_chord.note_names, ("Bb", "D", "F", "Ab"))
        self.assertEqual(flat_chord.pitch_classes, (10, 2, 5, 8))

    def test_parse_progression(self) -> None:
        progression = parse_progression("Dm7 | G7 | Cmaj7")

        self.assertTrue(all(isinstance(chord, Chord) for chord in progression))
        self.assertEqual(
            [chord.symbol for chord in progression],
            ["Dm7", "G7", "Cmaj7"],
        )
        self.assertEqual(format_progression(progression), "Dm7 | G7 | Cmaj7")

    def test_reject_empty_chord_and_progression(self) -> None:
        with self.assertRaisesRegex(ValueError, "cannot be empty"):
            parse_chord("   ")

        for text in ("", "   "):
            with self.subTest(text=text):
                with self.assertRaisesRegex(ValueError, "at least one chord"):
                    parse_progression(text)

    def test_reject_empty_bars(self) -> None:
        examples = {
            "Dm7 || G7": 2,
            "| Dm7 | G7": 1,
            "Dm7 | G7 |": 3,
        }

        for text, bar_number in examples.items():
            with self.subTest(text=text):
                with self.assertRaisesRegex(
                    ValueError,
                    rf"empty bar at position {bar_number}",
                ):
                    parse_progression(text)

    def test_reject_unsupported_chord_symbols(self) -> None:
        for symbol in ("H7", "Dm9", "C/E"):
            with self.subTest(symbol=symbol):
                with self.assertRaisesRegex(ValueError, "Unsupported chord symbol"):
                    parse_chord(symbol)

    def test_main_reports_input_errors_without_traceback(self) -> None:
        stderr = io.StringIO()

        with patch.object(app, "EXAMPLE_PROGRESSION", "Dm9"):
            with redirect_stderr(stderr):
                exit_code = app.main()

        self.assertEqual(exit_code, 1)
        self.assertIn("Error: Unsupported chord symbol", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
