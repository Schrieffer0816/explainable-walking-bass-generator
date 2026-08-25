"""Tests for transparent V2 musical weighting rules."""

import unittest

from src.explainable_bass.pitch import BassRange
from src.explainable_bass.rules import (
    EDGE_REGISTER_MULTIPLIER,
    EXACT_REPEAT_MULTIPLIER,
    LARGE_LEAP_MULTIPLIER,
    score_role_candidates,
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


if __name__ == "__main__":
    unittest.main()
