"""Transparent musical weighting rules for the V2 bass-line generator.

The FiloBass transition matrix supplies a *base* probability for each
chord-relative note role. This module turns each role into its concrete MIDI
octave choices and applies small, inspectable multipliers. It deliberately
does not choose the highest-scoring candidate: the generator still samples
from the resulting weights, so successive runs can remain varied.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Mapping, Optional, Sequence

from .pitch import BassRange, DEFAULT_BASS_RANGE, pitches_in_range


# Chord-relative roles used by the FiloBass transition matrices. The values
# are semitone offsets from the current chord root.
ROLE_INTERVALS = {
    "root": 0, "b2": 1, "2": 2, "b3": 3, "3": 4, "4": 5,
    "b5": 6, "5": 7, "b6": 8, "6": 9, "b7": 10, "7": 11,
}

# These are adjustable musical preferences, not hard rules.
BEAT_ONE_ROOT_MULTIPLIER = 2.0
PREFERRED_REGISTER_MULTIPLIER = 1.0
EDGE_REGISTER_MULTIPLIER = 0.6
MODERATE_LEAP_MULTIPLIER = 0.8  # Six or seven semitones.
LARGE_LEAP_MULTIPLIER = 0.5  # More than a perfect fifth.
EXACT_REPEAT_MULTIPLIER = 0.35


@dataclass(frozen=True)
class CandidateScore:
    """One concrete pitch candidate and every factor used to weight it."""

    role: str
    midi_note: int
    base_probability: float
    beat_multiplier: float
    register_multiplier: float
    interval_multiplier: float
    repeat_multiplier: float

    @property
    def final_weight(self) -> float:
        return (
            self.base_probability * self.beat_multiplier * self.register_multiplier
            * self.interval_multiplier * self.repeat_multiplier
        )


@dataclass(frozen=True)
class GenerationDecision:
    """A trace record for one beat of rule-scored generation."""

    bar_number: int
    beat: int
    chord_symbol: str
    previous_midi: Optional[int]
    selected_role: str
    selected_midi: int
    candidates: tuple[CandidateScore, ...]

    def to_dict(self) -> dict:
        return {
            "bar_number": self.bar_number,
            "beat": self.beat,
            "chord_symbol": self.chord_symbol,
            "previous_midi": self.previous_midi,
            "selected_role": self.selected_role,
            "selected_midi": self.selected_midi,
            "candidates": [
                {**asdict(candidate), "final_weight": candidate.final_weight}
                for candidate in self.candidates
            ],
        }


def interval_multiplier(previous_midi: Optional[int], candidate_midi: int) -> float:
    """Return a soft penalty for a larger-than-fifth melodic leap."""
    if previous_midi is None:
        return 1.0
    distance = abs(candidate_midi - previous_midi)
    if distance <= 5:
        return 1.0
    if distance <= 7:
        return MODERATE_LEAP_MULTIPLIER
    return LARGE_LEAP_MULTIPLIER


def score_role_candidates(
    role_probabilities: Mapping[str, float],
    root_pitch_class: int,
    beat: int,
    previous_midi: Optional[int] = None,
    bass_range: BassRange = DEFAULT_BASS_RANGE,
) -> tuple[CandidateScore, ...]:
    """Expand role probabilities into weighted concrete MIDI candidates.

    A role can occur in several octaves. Its original probability is divided
    equally among octave choices before applying musical preferences; a role
    therefore does not gain probability merely by having more available octaves.
    """
    if not 1 <= beat <= 4:
        raise ValueError("Beat must be between 1 and 4.")
    if not 0 <= root_pitch_class <= 11:
        raise ValueError("Root pitch class must be between 0 and 11.")

    candidates: list[CandidateScore] = []
    for role, probability in role_probabilities.items():
        if role not in ROLE_INTERVALS:
            raise ValueError(f"Unsupported chord-relative role: {role!r}")
        if probability < 0:
            raise ValueError("Role probabilities cannot be negative.")

        pitch_class = (root_pitch_class + ROLE_INTERVALS[role]) % 12
        octave_choices = pitches_in_range(pitch_class, bass_range.low, bass_range.high)
        if not octave_choices:
            continue
        base_probability = probability / len(octave_choices)
        for midi_note in octave_choices:
            candidates.append(CandidateScore(
                role=role,
                midi_note=midi_note,
                base_probability=base_probability,
                beat_multiplier=(BEAT_ONE_ROOT_MULTIPLIER if beat == 1 and role == "root" else 1.0),
                register_multiplier=(PREFERRED_REGISTER_MULTIPLIER if bass_range.is_preferred(midi_note) else EDGE_REGISTER_MULTIPLIER),
                interval_multiplier=interval_multiplier(previous_midi, midi_note),
                repeat_multiplier=(EXACT_REPEAT_MULTIPLIER if midi_note == previous_midi else 1.0),
            ))

    if not candidates or sum(candidate.final_weight for candidate in candidates) <= 0:
        raise ValueError("The musical rules produced no usable pitch candidates.")
    return tuple(candidates)


def save_generation_trace(
    decisions: Sequence[GenerationDecision], output_path: Path | str
) -> Path:
    """Save an inspectable V2 decision trace without altering the MIDI output."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps([decision.to_dict() for decision in decisions], indent=2),
        encoding="utf-8",
    )
    return path
