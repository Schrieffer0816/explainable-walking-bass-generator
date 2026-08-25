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
import math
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
APPROACH_NOTE_MULTIPLIER = 2.5
FINAL_ROOT_MULTIPLIER = 2.0
FINAL_FIFTH_MULTIPLIER = 1.5
OCTAVE_DISTANCE_DECAY = 0.45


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
    approach_multiplier: float
    ending_multiplier: float

    @property
    def final_weight(self) -> float:
        return (
            self.base_probability * self.beat_multiplier * self.register_multiplier
            * self.interval_multiplier * self.repeat_multiplier
            * self.approach_multiplier * self.ending_multiplier
        )


@dataclass(frozen=True)
class GenerationDecision:
    """A trace record for one beat of rule-scored generation."""

    bar_number: int
    beat: int
    chord_symbol: str
    previous_midi: Optional[int]
    next_root_pitch_class: Optional[int]
    is_final_note: bool
    selected_role: str
    selected_midi: int
    candidates: tuple[CandidateScore, ...]

    def to_dict(self) -> dict:
        return {
            "bar_number": self.bar_number,
            "beat": self.beat,
            "chord_symbol": self.chord_symbol,
            "previous_midi": self.previous_midi,
            "next_root_pitch_class": self.next_root_pitch_class,
            "is_final_note": self.is_final_note,
            "selected_role": self.selected_role,
            "selected_midi": self.selected_midi,
            "candidates": [
                {**asdict(candidate), "final_weight": candidate.final_weight}
                for candidate in self.candidates
            ],
        }


@dataclass(frozen=True)
class RoleScore:
    """A chord-relative role score used by V2.1's first sampling layer."""

    role: str
    pitch_class: int
    base_probability: float
    beat_multiplier: float
    approach_multiplier: float
    ending_multiplier: float

    @property
    def final_weight(self) -> float:
        return (
            self.base_probability * self.beat_multiplier
            * self.approach_multiplier * self.ending_multiplier
        )


@dataclass(frozen=True)
class OctaveScore:
    """A concrete octave score used by V2.1's second sampling layer."""

    midi_note: int
    distance_semitones: int
    distance_multiplier: float
    register_multiplier: float
    repeat_multiplier: float

    @property
    def final_weight(self) -> float:
        return (
            self.distance_multiplier * self.register_multiplier
            * self.repeat_multiplier
        )


@dataclass(frozen=True)
class TwoStageGenerationDecision:
    """An explainable V2.1 decision containing role and octave sampling."""

    bar_number: int
    beat: int
    chord_symbol: str
    previous_midi: Optional[int]
    octave_reference_midi: int
    next_root_pitch_class: Optional[int]
    is_final_note: bool
    selected_role: str
    selected_midi: int
    role_candidates: tuple[RoleScore, ...]
    octave_candidates: tuple[OctaveScore, ...]

    def to_dict(self) -> dict:
        return {
            "bar_number": self.bar_number,
            "beat": self.beat,
            "chord_symbol": self.chord_symbol,
            "previous_midi": self.previous_midi,
            "octave_reference_midi": self.octave_reference_midi,
            "next_root_pitch_class": self.next_root_pitch_class,
            "is_final_note": self.is_final_note,
            "selected_role": self.selected_role,
            "selected_midi": self.selected_midi,
            "role_candidates": [
                {**asdict(candidate), "final_weight": candidate.final_weight}
                for candidate in self.role_candidates
            ],
            "octave_candidates": [
                {**asdict(candidate), "final_weight": candidate.final_weight}
                for candidate in self.octave_candidates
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


def score_roles(
    role_probabilities: Mapping[str, float],
    root_pitch_class: int,
    beat: int,
    next_root_pitch_class: Optional[int] = None,
    is_final_note: bool = False,
) -> tuple[RoleScore, ...]:
    """Score roles before V2.1 independently chooses their concrete octave."""
    if not 1 <= beat <= 4:
        raise ValueError("Beat must be between 1 and 4.")
    if not 0 <= root_pitch_class <= 11:
        raise ValueError("Root pitch class must be between 0 and 11.")
    if next_root_pitch_class is not None and not 0 <= next_root_pitch_class <= 11:
        raise ValueError("Next root pitch class must be between 0 and 11.")

    candidates: list[RoleScore] = []
    for role, probability in role_probabilities.items():
        if role not in ROLE_INTERVALS:
            raise ValueError(f"Unsupported chord-relative role: {role!r}")
        if probability < 0:
            raise ValueError("Role probabilities cannot be negative.")

        pitch_class = (root_pitch_class + ROLE_INTERVALS[role]) % 12
        is_approach_note = (
            beat == 4
            and next_root_pitch_class is not None
            and pitch_class
            in {
                (next_root_pitch_class - 1) % 12,
                (next_root_pitch_class + 1) % 12,
            }
        )
        if is_final_note and role == "root":
            ending_multiplier = FINAL_ROOT_MULTIPLIER
        elif is_final_note and role == "5":
            ending_multiplier = FINAL_FIFTH_MULTIPLIER
        else:
            ending_multiplier = 1.0
        candidates.append(RoleScore(
            role=role,
            pitch_class=pitch_class,
            base_probability=probability,
            beat_multiplier=(
                BEAT_ONE_ROOT_MULTIPLIER if beat == 1 and role == "root" else 1.0
            ),
            approach_multiplier=(APPROACH_NOTE_MULTIPLIER if is_approach_note else 1.0),
            ending_multiplier=ending_multiplier,
        ))

    if not candidates or sum(candidate.final_weight for candidate in candidates) <= 0:
        raise ValueError("The musical rules produced no usable role candidates.")
    return tuple(candidates)


def score_octave_candidates(
    pitch_class: int,
    reference_midi: int,
    previous_midi: Optional[int] = None,
    bass_range: BassRange = DEFAULT_BASS_RANGE,
) -> tuple[OctaveScore, ...]:
    """Score concrete octaves with exponential distance decay.

    The nearest octave is strongly favoured, but no octave is ruled out solely
    by distance. This restores V1's smooth voice-leading tendency while
    preserving V2.1's stochastic output.
    """
    octave_choices = pitches_in_range(pitch_class, bass_range.low, bass_range.high)
    candidates = tuple(
        OctaveScore(
            midi_note=midi_note,
            distance_semitones=abs(midi_note - reference_midi),
            distance_multiplier=math.exp(
                -OCTAVE_DISTANCE_DECAY * abs(midi_note - reference_midi)
            ),
            register_multiplier=(
                PREFERRED_REGISTER_MULTIPLIER
                if bass_range.is_preferred(midi_note)
                else EDGE_REGISTER_MULTIPLIER
            ),
            repeat_multiplier=(
                EXACT_REPEAT_MULTIPLIER if midi_note == previous_midi else 1.0
            ),
        )
        for midi_note in octave_choices
    )
    if not candidates or sum(candidate.final_weight for candidate in candidates) <= 0:
        raise ValueError("The octave rules produced no usable pitch candidates.")
    return candidates


def score_role_candidates(
    role_probabilities: Mapping[str, float],
    root_pitch_class: int,
    beat: int,
    previous_midi: Optional[int] = None,
    bass_range: BassRange = DEFAULT_BASS_RANGE,
    next_root_pitch_class: Optional[int] = None,
    is_final_note: bool = False,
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
    if next_root_pitch_class is not None and not 0 <= next_root_pitch_class <= 11:
        raise ValueError("Next root pitch class must be between 0 and 11.")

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
            is_approach_note = (
                beat == 4
                and next_root_pitch_class is not None
                and midi_note % 12
                in {
                    (next_root_pitch_class - 1) % 12,
                    (next_root_pitch_class + 1) % 12,
                }
            )
            role_interval = (midi_note - root_pitch_class) % 12
            if is_final_note and role_interval == ROLE_INTERVALS["root"]:
                ending_multiplier = FINAL_ROOT_MULTIPLIER
            elif is_final_note and role_interval == ROLE_INTERVALS["5"]:
                ending_multiplier = FINAL_FIFTH_MULTIPLIER
            else:
                ending_multiplier = 1.0
            candidates.append(CandidateScore(
                role=role,
                midi_note=midi_note,
                base_probability=base_probability,
                beat_multiplier=(BEAT_ONE_ROOT_MULTIPLIER if beat == 1 and role == "root" else 1.0),
                register_multiplier=(PREFERRED_REGISTER_MULTIPLIER if bass_range.is_preferred(midi_note) else EDGE_REGISTER_MULTIPLIER),
                interval_multiplier=interval_multiplier(previous_midi, midi_note),
                repeat_multiplier=(EXACT_REPEAT_MULTIPLIER if midi_note == previous_midi else 1.0),
                approach_multiplier=(APPROACH_NOTE_MULTIPLIER if is_approach_note else 1.0),
                ending_multiplier=ending_multiplier,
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
