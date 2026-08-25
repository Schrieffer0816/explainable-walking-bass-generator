"""Tests for the uniform-random bass-line generator."""

import random
import unittest

from src.explainable_bass.chords import parse_progression
from src.explainable_bass.generator import (
    BEATS_PER_BAR,
    QUARTER_NOTE_BEATS,
    generate_probability_based_bass_line,
    generate_approach_and_resolution_bass_line,
    generate_rule_scored_bass_line,
    generate_uniform_random_bass_line,
)
from src.explainable_bass.pitch import (
    BassRange,
    chord_pitches_in_range,
)


class UniformRandomGeneratorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.progression = parse_progression("Dm7 | G7 | Cmaj7")

    def test_generate_four_quarter_notes_per_chord(self) -> None:
        bass_line = generate_uniform_random_bass_line(self.progression, seed=42)

        self.assertEqual(len(bass_line), 12)
        for bar_number in range(1, 4):
            bar = [note for note in bass_line if note.bar_number == bar_number]
            self.assertEqual(len(bar), BEATS_PER_BAR)
            self.assertEqual([note.beat for note in bar], [1, 2, 3, 4])
            self.assertTrue(
                all(note.duration_beats == QUARTER_NOTE_BEATS for note in bar)
            )

    def test_every_note_is_a_current_chord_tone_in_range(self) -> None:
        bass_line = generate_uniform_random_bass_line(self.progression, seed=7)

        for chord, bar_number in zip(self.progression, range(1, 4)):
            candidates = set(chord_pitches_in_range(chord))
            bar = [note for note in bass_line if note.bar_number == bar_number]

            self.assertTrue(all(note.midi_note in candidates for note in bar))
            self.assertTrue(all(note.chord_symbol == chord.symbol for note in bar))
            self.assertTrue(
                all(note.pitch_class in chord.pitch_classes for note in bar)
            )

    def test_same_seed_reproduces_the_same_line(self) -> None:
        first = generate_uniform_random_bass_line(self.progression, seed=2026)
        second = generate_uniform_random_bass_line(self.progression, seed=2026)

        self.assertEqual(first, second)

    def test_original_seed_42_example_is_unchanged(self) -> None:
        bass_line = generate_uniform_random_bass_line(self.progression, seed=42)

        self.assertEqual(
            [note.midi_note for note in bass_line],
            [60, 33, 29, 41, 38, 38, 35, 31, 59, 60, 52, 31],
        )

    def test_generation_does_not_change_global_random_state(self) -> None:
        random.seed(1234)
        expected = random.random()

        random.seed(1234)
        generate_uniform_random_bass_line(self.progression, seed=42)
        actual = random.random()

        self.assertEqual(actual, expected)

    def test_custom_range_is_respected(self) -> None:
        compact_range = BassRange(
            low=36,
            high=48,
            preferred_low=40,
            preferred_high=48,
        )

        bass_line = generate_uniform_random_bass_line(
            self.progression,
            seed=42,
            bass_range=compact_range,
        )

        self.assertTrue(
            all(compact_range.contains(note.midi_note) for note in bass_line)
        )

    def test_reject_empty_progression(self) -> None:
        with self.assertRaisesRegex(ValueError, "at least one chord"):
            generate_uniform_random_bass_line([], seed=42)

    def test_reject_range_with_no_chord_tones(self) -> None:
        single_pitch_range = BassRange(
            low=28,
            high=28,
            preferred_low=28,
            preferred_high=28,
        )

        with self.assertRaisesRegex(ValueError, "has no notes"):
            generate_uniform_random_bass_line(
                parse_progression("Dm7"),
                seed=42,
                bass_range=single_pitch_range,
            )


class ProbabilityBasedGeneratorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.progression = parse_progression("Dm7 | G7 | Cmaj7")

    def test_generate_four_notes_per_chord_inside_bass_range(self) -> None:
        bass_line = generate_probability_based_bass_line(
            self.progression,
            seed=42,
        )

        self.assertEqual(len(bass_line), 12)
        for bar_number in range(1, 4):
            bar = [note for note in bass_line if note.bar_number == bar_number]
            self.assertEqual([note.beat for note in bar], [1, 2, 3, 4])
        self.assertTrue(
            all(note.duration_beats == QUARTER_NOTE_BEATS for note in bass_line)
        )
        self.assertTrue(
            all(28 <= note.midi_note <= 60 for note in bass_line)
        )

    def test_same_seed_reproduces_the_same_probability_line(self) -> None:
        first = generate_probability_based_bass_line(self.progression, seed=2026)
        second = generate_probability_based_bass_line(self.progression, seed=2026)

        self.assertEqual(first, second)

    def test_reject_unsupported_chord_types(self) -> None:
        with self.assertRaisesRegex(ValueError, "does not support"):
            generate_probability_based_bass_line(
                parse_progression("Dm | G7"),
                seed=42,
            )

    def test_rule_scored_generator_returns_reproducible_notes_and_trace(self) -> None:
        first_notes, first_trace = generate_rule_scored_bass_line(
            self.progression,
            seed=42,
        )
        second_notes, second_trace = generate_rule_scored_bass_line(
            self.progression,
            seed=42,
        )

        self.assertEqual(first_notes, second_notes)
        self.assertEqual(len(first_notes), len(self.progression) * BEATS_PER_BAR)
        self.assertEqual(len(first_trace), len(first_notes))
        self.assertEqual(first_trace, second_trace)
        self.assertTrue(all(decision.candidates for decision in first_trace))

    def test_v21_trace_marks_approach_and_final_context(self) -> None:
        notes, trace = generate_approach_and_resolution_bass_line(
            self.progression,
            seed=42,
        )

        self.assertEqual(len(notes), 12)
        self.assertEqual(trace[3].next_root_pitch_class, 7)  # Dm7 -> G7
        self.assertTrue(any(
            candidate.approach_multiplier > 1.0
            for candidate in trace[3].role_candidates
        ))
        self.assertTrue(trace[-1].is_final_note)
        self.assertTrue(any(
            candidate.ending_multiplier > 1.0
            for candidate in trace[-1].role_candidates
        ))
        self.assertTrue(all(decision.octave_candidates for decision in trace))


if __name__ == "__main__":
    unittest.main()
