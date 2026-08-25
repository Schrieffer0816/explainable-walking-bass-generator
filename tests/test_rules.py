"""Tests for transparent V2 musical weighting rules."""

import unittest

from src.explainable_bass.pitch import BassRange
from src.explainable_bass.rules import (
    APPROACH_NOTE_MULTIPLIER,
    EDGE_REGISTER_MULTIPLIER,
    EXACT_REPEAT_MULTIPLIER,
    LARGE_LEAP_MULTIPLIER,
    FINAL_FIFTH_MULTIPLIER,
    FINAL_ROOT_MULTIPLIER,
    OCTAVE_DISTANCE_DECAY,
    score_octave_candidates,
    score_role_candidates,
    score_roles,
)


COMPACT_RANGE = BassRange(low=36, high=48, preferred_low=40, preferred_high=48)


def _candidate(candidates, role, midi_note):
    return next(candidate for candidate in candidates if candidate.role == role and candidate.midi_note == midi_note)


class RuleScoringTests(unittest.TestCase):
    def test_beat_one_gives_root_candidate_a_larger_weight(self) -> None:
        candidates = score_role_candidates(
            {"root": 0.5, "b3": 0.5}, root_pitch_class=2, beat=1,
            bass_range=COMPACT_RANGE,
        )
        self.assertGreater(
            _candidate(candidates, "root", 38).final_weight,
            _candidate(candidates, "b3", 41).final_weight,
        )

    def test_preferred_register_receives_a_bonus(self) -> None:
        candidates = score_role_candidates(
            {"root": 1.0}, root_pitch_class=0, beat=2, bass_range=COMPACT_RANGE,
        )
        self.assertEqual(
            _candidate(candidates, "root", 36).register_multiplier,
            EDGE_REGISTER_MULTIPLIER,
        )
        self.assertEqual(_candidate(candidates, "root", 48).register_multiplier, 1.0)

    def test_repeat_and_large_leap_are_soft_penalties(self) -> None:
        candidates = score_role_candidates(
            {"root": 0.5, "b3": 0.5}, root_pitch_class=2, beat=2,
            previous_midi=38,
            bass_range=BassRange(low=36, high=53, preferred_low=36, preferred_high=53),
        )
        self.assertEqual(
            _candidate(candidates, "root", 38).repeat_multiplier,
            EXACT_REPEAT_MULTIPLIER,
        )
        self.assertEqual(
            _candidate(candidates, "b3", 53).interval_multiplier,
            LARGE_LEAP_MULTIPLIER,
        )

    def test_beat_four_neighbours_of_next_root_get_approach_bonus(self) -> None:
        candidates = score_roles(
            {"3": 0.25, "b5": 0.25, "root": 0.5},
            root_pitch_class=2,  # Dm7
            beat=4,
            next_root_pitch_class=7,  # next chord is G7
        )
        self.assertEqual(
            next(candidate for candidate in candidates if candidate.role == "3").approach_multiplier,
            APPROACH_NOTE_MULTIPLIER,
        )
        self.assertEqual(
            next(candidate for candidate in candidates if candidate.role == "b5").approach_multiplier,
            APPROACH_NOTE_MULTIPLIER,
        )
        self.assertEqual(
            next(candidate for candidate in candidates if candidate.role == "root").approach_multiplier,
            1.0,
        )

    def test_final_note_prefers_current_root_and_fifth(self) -> None:
        candidates = score_roles(
            {"root": 1 / 3, "5": 1 / 3, "3": 1 / 3},
            root_pitch_class=0,
            beat=4,
            is_final_note=True,
        )
        self.assertEqual(next(candidate for candidate in candidates if candidate.role == "root").ending_multiplier, FINAL_ROOT_MULTIPLIER)
        self.assertEqual(next(candidate for candidate in candidates if candidate.role == "5").ending_multiplier, FINAL_FIFTH_MULTIPLIER)
        self.assertEqual(next(candidate for candidate in candidates if candidate.role == "3").ending_multiplier, 1.0)

    def test_nearest_octave_has_an_exponentially_larger_weight(self) -> None:
        candidates = score_octave_candidates(
            pitch_class=9,  # A
            reference_midi=38,  # D2
            bass_range=BassRange(low=33, high=57, preferred_low=40, preferred_high=48),
        )
        a1 = next(candidate for candidate in candidates if candidate.midi_note == 33)
        a3 = next(candidate for candidate in candidates if candidate.midi_note == 57)
        self.assertEqual(a1.distance_semitones, 5)
        self.assertEqual(a3.distance_semitones, 19)
        self.assertGreater(a1.final_weight, a3.final_weight)
        self.assertGreater(OCTAVE_DISTANCE_DECAY, 0)


if __name__ == "__main__":
    unittest.main()
