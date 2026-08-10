"""Tests for note, MIDI, and bass-range helpers."""

import unittest

from src.explainable_bass.chords import parse_chord
from src.explainable_bass.pitch import (
    BassRange,
    DEFAULT_BASS_RANGE,
    chord_pitches_in_range,
    choose_nearest_pitch,
    midi_to_note_name,
    note_name_to_midi,
    note_name_to_pitch_class,
    pitch_classes_in_range,
    pitches_in_range,
)


class PitchConversionTests(unittest.TestCase):
    def test_note_names_to_pitch_classes(self) -> None:
        examples = {
            "C": 0,
            "C#": 1,
            "Db": 1,
            "E#": 5,
            "Abb": 7,
        }

        for note_name, expected in examples.items():
            with self.subTest(note_name=note_name):
                self.assertEqual(note_name_to_pitch_class(note_name), expected)

    def test_note_names_to_midi(self) -> None:
        examples = {
            "C-1": 0,
            "E1": 28,
            "C2": 36,
            "D2": 38,
            "F2": 41,
            "A2": 45,
            "C3": 48,
            "G#2": 44,
            "Ab2": 44,
            "B#3": 60,
            "Cb4": 59,
            "G9": 127,
        }

        for note_name, expected in examples.items():
            with self.subTest(note_name=note_name):
                self.assertEqual(note_name_to_midi(note_name), expected)

    def test_midi_to_note_names_uses_stable_sharp_spelling(self) -> None:
        examples = {
            0: "C-1",
            38: "D2",
            41: "F2",
            44: "G#2",
            60: "C4",
            127: "G9",
        }

        for midi_note, expected in examples.items():
            with self.subTest(midi_note=midi_note):
                self.assertEqual(midi_to_note_name(midi_note), expected)

    def test_reject_invalid_notes_and_midi_values(self) -> None:
        for note_name in ("H2", "C#", "C10", "Db-2"):
            with self.subTest(note_name=note_name):
                with self.assertRaises(ValueError):
                    note_name_to_midi(note_name)

        for midi_note in (-1, 128):
            with self.subTest(midi_note=midi_note):
                with self.assertRaises(ValueError):
                    midi_to_note_name(midi_note)


class BassRangeTests(unittest.TestCase):
    def test_default_range_boundaries(self) -> None:
        self.assertEqual(DEFAULT_BASS_RANGE.low, 28)
        self.assertEqual(DEFAULT_BASS_RANGE.high, 60)
        self.assertEqual(DEFAULT_BASS_RANGE.preferred_low, 40)
        self.assertEqual(DEFAULT_BASS_RANGE.preferred_high, 48)
        self.assertTrue(DEFAULT_BASS_RANGE.contains(28))
        self.assertTrue(DEFAULT_BASS_RANGE.contains(60))
        self.assertTrue(DEFAULT_BASS_RANGE.is_preferred(45))
        self.assertFalse(DEFAULT_BASS_RANGE.is_preferred(38))

    def test_reject_invalid_range_configuration(self) -> None:
        with self.assertRaisesRegex(ValueError, "low note"):
            BassRange(low=60, high=28, preferred_low=40, preferred_high=48)
        with self.assertRaisesRegex(ValueError, "preferred range"):
            BassRange(low=28, high=60, preferred_low=20, preferred_high=48)

    def test_expand_one_pitch_class(self) -> None:
        self.assertEqual(pitches_in_range(2, 28, 60), (38, 50))

    def test_expand_dm7_across_the_default_range(self) -> None:
        chord = parse_chord("Dm7")

        self.assertEqual(
            chord_pitches_in_range(chord),
            (29, 33, 36, 38, 41, 45, 48, 50, 53, 57, 60),
        )

    def test_expand_pitch_classes_sorted_without_duplicates(self) -> None:
        self.assertEqual(
            pitch_classes_in_range((2, 9, 2), 36, 50),
            (38, 45, 50),
        )

    def test_choose_nearest_pitch(self) -> None:
        self.assertEqual(choose_nearest_pitch(9, previous_midi=41), 45)
        self.assertEqual(choose_nearest_pitch(2, previous_midi=47), 50)


if __name__ == "__main__":
    unittest.main()
