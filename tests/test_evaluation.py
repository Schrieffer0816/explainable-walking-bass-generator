"""Tests for simple bass-line evaluation metrics."""

import unittest

from src.explainable_bass.chords import parse_progression
from src.explainable_bass.evaluation import evaluate_bass_line
from src.explainable_bass.generator import BassNote


class EvaluationTests(unittest.TestCase):
    def test_measure_expected_metrics(self) -> None:
        chords = parse_progression("Dm7")
        bass_line = [
            BassNote(38, 1, 1, 1.0, "Dm7"),  # D2
            BassNote(38, 1, 2, 1.0, "Dm7"),  # D2
            BassNote(41, 1, 3, 1.0, "Dm7"),  # F2
            BassNote(45, 1, 4, 1.0, "Dm7"),  # A2
        ]

        metrics = evaluate_bass_line(bass_line, chords)

        self.assertEqual(metrics["average_abs_interval_semitones"], 2.333)
        self.assertEqual(metrics["max_abs_interval_semitones"], 4)
        self.assertEqual(metrics["large_jump_count"], 0)
        self.assertEqual(metrics["repeated_note_count"], 1)
        self.assertEqual(metrics["first_beat_root_rate"], 1.0)
        self.assertEqual(metrics["chord_tone_rate"], 1.0)

    def test_reject_missing_notes(self) -> None:
        chords = parse_progression("Dm7")
        incomplete_line = [
            BassNote(38, 1, 1, 1.0, "Dm7"),
            BassNote(41, 1, 2, 1.0, "Dm7"),
            BassNote(45, 1, 3, 1.0, "Dm7"),
        ]

        with self.assertRaisesRegex(ValueError, "Expected 4 notes"):
            evaluate_bass_line(incomplete_line, chords)


if __name__ == "__main__":
    unittest.main()
