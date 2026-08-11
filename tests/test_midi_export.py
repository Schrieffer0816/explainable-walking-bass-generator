"""Tests for Standard MIDI File export."""

import tempfile
import unittest
from pathlib import Path

import mido

from src.explainable_bass.chords import parse_progression
from src.explainable_bass.generator import (
    BassNote,
    generate_uniform_random_bass_line,
)
from src.explainable_bass.midi_export import (
    ACOUSTIC_BASS_PROGRAM,
    DEFAULT_TICKS_PER_BEAT,
    export_bass_line_to_midi,
)


class MidiExportTests(unittest.TestCase):
    def setUp(self) -> None:
        progression = parse_progression("Dm7 | G7 | Cmaj7")
        self.bass_line = generate_uniform_random_bass_line(
            progression,
            seed=42,
        )

    def test_export_standard_midi_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "nested" / "bass.mid"

            saved_path = export_bass_line_to_midi(
                self.bass_line,
                output_path,
                bpm=120,
            )

            self.assertEqual(saved_path, output_path.resolve())
            self.assertTrue(saved_path.exists())

            midi_file = mido.MidiFile(saved_path)
            self.assertEqual(midi_file.type, 0)
            self.assertEqual(midi_file.ticks_per_beat, DEFAULT_TICKS_PER_BEAT)
            self.assertEqual(len(midi_file.tracks), 1)

            messages = list(midi_file.tracks[0])
            note_on_messages = [
                message
                for message in messages
                if message.type == "note_on" and message.velocity > 0
            ]
            note_off_messages = [
                message for message in messages if message.type == "note_off"
            ]

            self.assertEqual(
                [message.note for message in note_on_messages],
                [note.midi_note for note in self.bass_line],
            )
            self.assertEqual(len(note_off_messages), len(self.bass_line))
            self.assertTrue(
                all(
                    message.time == DEFAULT_TICKS_PER_BEAT
                    for message in note_off_messages
                )
            )

            program_change = next(
                message for message in messages if message.type == "program_change"
            )
            time_signature = next(
                message for message in messages if message.type == "time_signature"
            )
            tempo = next(message for message in messages if message.type == "set_tempo")

            self.assertEqual(program_change.program, ACOUSTIC_BASS_PROGRAM)
            self.assertEqual((time_signature.numerator, time_signature.denominator), (4, 4))
            self.assertEqual(tempo.tempo, mido.bpm2tempo(120))
            self.assertAlmostEqual(midi_file.length, 6.0, places=3)

    def test_reject_empty_bass_line(self) -> None:
        with self.assertRaisesRegex(ValueError, "empty bass line"):
            export_bass_line_to_midi([], "unused.mid")

    def test_reject_invalid_export_settings(self) -> None:
        invalid_arguments = (
            {"bpm": 0},
            {"velocity": 0},
            {"velocity": 128},
            {"program": -1},
            {"ticks_per_beat": 0},
        )

        for arguments in invalid_arguments:
            with self.subTest(arguments=arguments):
                with self.assertRaises((TypeError, ValueError)):
                    export_bass_line_to_midi(
                        self.bass_line,
                        "unused.mid",
                        **arguments,
                    )

    def test_reject_non_positive_note_duration(self) -> None:
        invalid_note = BassNote(
            midi_note=38,
            bar_number=1,
            beat=1,
            duration_beats=0,
            chord_symbol="Dm7",
        )

        with self.assertRaisesRegex(ValueError, "positive duration"):
            export_bass_line_to_midi([invalid_note], "unused.mid")


if __name__ == "__main__":
    unittest.main()
