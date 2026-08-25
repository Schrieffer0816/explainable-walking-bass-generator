"""Bass-line generation algorithms, beginning with a uniform-random baseline."""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence

from .chords import Chord
from .pitch import (
    BassRange,
    DEFAULT_BASS_RANGE,
    choose_nearest_pitch,
    chord_pitches_in_range,
)
from .rules import (
    GenerationDecision,
    ROLE_INTERVALS,
    TwoStageGenerationDecision,
    score_octave_candidates,
    score_role_candidates,
    score_roles,
)


BEATS_PER_BAR = 4
QUARTER_NOTE_BEATS = 1.0
INITIAL_REFERENCE_MIDI = 43  # G2
DEFAULT_TRANSITION_MATRIX_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "transition_matrices.json"
)

QUALITY_TO_MATRIX_TYPE = {
    "minor7": "m7",
    "dominant7": "7",
    "major7": "maj7",
}

@dataclass(frozen=True)
class BassNote:
    """One generated bass note and its position in the chord progression."""

    midi_note: int
    bar_number: int
    beat: int
    duration_beats: float
    chord_symbol: str

    @property
    def pitch_class(self) -> int:
        """Return the note without octave information as an integer from 0-11."""
        return self.midi_note % 12


def generate_uniform_random_bass_line(
    chords: Sequence[Chord],
    seed: Optional[int] = None,
    bass_range: BassRange = DEFAULT_BASS_RANGE,
) -> list[BassNote]:
    """Generate a uniform-random bass-line baseline.

    Every chord occupies one 4/4 bar. Each beat receives one quarter note drawn
    uniformly from every concrete MIDI chord tone inside ``bass_range``.

    This baseline intentionally has no first-beat root rule, voice-leading
    preference, repetition penalty, or approach-note logic. Its purpose is to
    demonstrate what remains unsolved when notes are harmonically valid but
    otherwise selected without musical context.
    """
    if not chords:
        raise ValueError("A bass line requires at least one chord.")

    # A local random-number generator makes seeded results reproducible without
    # changing Python's process-wide random state.
    rng = random.Random(seed)
    generated_notes: list[BassNote] = []

    for bar_number, chord in enumerate(chords, start=1):
        candidates = chord_pitches_in_range(chord, bass_range)
        if not candidates:
            raise ValueError(
                f"Chord {chord.symbol!r} has no notes inside the bass range."
            )

        for beat in range(1, BEATS_PER_BAR + 1):
            generated_notes.append(
                BassNote(
                    midi_note=rng.choice(candidates),
                    bar_number=bar_number,
                    beat=beat,
                    duration_beats=QUARTER_NOTE_BEATS,
                    chord_symbol=chord.symbol,
                )
            )

    return generated_notes


def _role_probabilities(role_entries) -> dict[str, float]:
    """Extract probability values from a transition-matrix entry."""
    return {role: entry["probability"] for role, entry in role_entries.items()}


def generate_rule_scored_bass_line(
    chords: Sequence[Chord],
    seed: Optional[int] = None,
    bass_range: BassRange = DEFAULT_BASS_RANGE,
    matrix_path: Path = DEFAULT_TRANSITION_MATRIX_PATH,
) -> tuple[list[BassNote], list[GenerationDecision]]:
    """Generate V2 notes from FiloBass probabilities plus soft musical rules.

    Each concrete MIDI candidate starts with a FiloBass role probability and is
    then multiplied by beat, register, interval, and repeat preferences. The
    final selection still uses weighted random sampling.
    """
    return _generate_scored_bass_line(
        chords,
        seed=seed,
        bass_range=bass_range,
        matrix_path=matrix_path,
        use_cross_bar_rules=False,
    )


def generate_approach_and_resolution_bass_line(
    chords: Sequence[Chord],
    seed: Optional[int] = None,
    bass_range: BassRange = DEFAULT_BASS_RANGE,
    matrix_path: Path = DEFAULT_TRANSITION_MATRIX_PATH,
) -> tuple[list[BassNote], list[TwoStageGenerationDecision]]:
    """Generate V2.1 notes with cross-bar approach and final-note preferences.

    The first layer scores FiloBass roles with V2's beat, approach, and ending
    rules. The second layer samples only the chosen role's octaves using an
    exponential distance preference, register preference, and repeat penalty.
    """
    if not chords:
        raise ValueError("A bass line requires at least one chord.")
    unsupported = [
        chord.symbol for chord in chords if chord.quality not in QUALITY_TO_MATRIX_TYPE
    ]
    if unsupported:
        raise ValueError("The probability model does not support: " + ", ".join(unsupported))

    with Path(matrix_path).open(encoding="utf-8") as matrix_file:
        matrices = json.load(matrix_file)

    rng = random.Random(seed)
    generated_notes: list[BassNote] = []
    decisions: list[TwoStageGenerationDecision] = []
    previous_midi: Optional[int] = None

    for bar_number, chord in enumerate(chords, start=1):
        matrix_type = QUALITY_TO_MATRIX_TYPE[chord.quality]
        chord_data = matrices["chord_types"][matrix_type]
        current_role: Optional[str] = None

        for beat in range(1, BEATS_PER_BAR + 1):
            if beat == 1:
                role_entries = chord_data["starting_roles"]["roles"]
            else:
                transition_name = f"beat_{beat - 1}_to_{beat}"
                transition = chord_data["transitions"][transition_name].get(current_role)
                if transition is None:
                    raise ValueError(
                        f"No {transition_name} choices for role {current_role!r} "
                        f"in chord type {matrix_type!r}."
                    )
                role_entries = transition["roles"]

            next_root_pitch_class = (
                chords[bar_number].root_pitch_class
                if beat == BEATS_PER_BAR and bar_number < len(chords)
                else None
            )
            is_final_note = bar_number == len(chords) and beat == BEATS_PER_BAR
            role_candidates = score_roles(
                _role_probabilities(role_entries),
                root_pitch_class=chord.root_pitch_class,
                beat=beat,
                next_root_pitch_class=next_root_pitch_class,
                is_final_note=is_final_note,
            )
            selected_role = rng.choices(
                role_candidates,
                weights=[candidate.final_weight for candidate in role_candidates],
                k=1,
            )[0]
            octave_reference_midi = (
                INITIAL_REFERENCE_MIDI if previous_midi is None else previous_midi
            )
            octave_candidates = score_octave_candidates(
                selected_role.pitch_class,
                reference_midi=octave_reference_midi,
                previous_midi=previous_midi,
                bass_range=bass_range,
            )
            selected_octave = rng.choices(
                octave_candidates,
                weights=[candidate.final_weight for candidate in octave_candidates],
                k=1,
            )[0]
            current_role = selected_role.role
            generated_notes.append(BassNote(
                midi_note=selected_octave.midi_note,
                bar_number=bar_number,
                beat=beat,
                duration_beats=QUARTER_NOTE_BEATS,
                chord_symbol=chord.symbol,
            ))
            decisions.append(TwoStageGenerationDecision(
                bar_number=bar_number,
                beat=beat,
                chord_symbol=chord.symbol,
                previous_midi=previous_midi,
                octave_reference_midi=octave_reference_midi,
                next_root_pitch_class=next_root_pitch_class,
                is_final_note=is_final_note,
                selected_role=selected_role.role,
                selected_midi=selected_octave.midi_note,
                role_candidates=role_candidates,
                octave_candidates=octave_candidates,
            ))
            previous_midi = selected_octave.midi_note

    return generated_notes, decisions


def _generate_scored_bass_line(
    chords: Sequence[Chord],
    seed: Optional[int],
    bass_range: BassRange,
    matrix_path: Path,
    use_cross_bar_rules: bool,
) -> tuple[list[BassNote], list[GenerationDecision]]:
    """Implement shared V2/V2.1 sampling while preserving each version's rules."""
    if not chords:
        raise ValueError("A bass line requires at least one chord.")
    unsupported = [
        chord.symbol for chord in chords if chord.quality not in QUALITY_TO_MATRIX_TYPE
    ]
    if unsupported:
        raise ValueError("The probability model does not support: " + ", ".join(unsupported))

    with Path(matrix_path).open(encoding="utf-8") as matrix_file:
        matrices = json.load(matrix_file)

    rng = random.Random(seed)
    generated_notes: list[BassNote] = []
    decisions: list[GenerationDecision] = []
    previous_midi: Optional[int] = None

    for bar_number, chord in enumerate(chords, start=1):
        matrix_type = QUALITY_TO_MATRIX_TYPE[chord.quality]
        chord_data = matrices["chord_types"][matrix_type]
        current_role: Optional[str] = None

        for beat in range(1, BEATS_PER_BAR + 1):
            if beat == 1:
                role_entries = chord_data["starting_roles"]["roles"]
            else:
                transition_name = f"beat_{beat - 1}_to_{beat}"
                transition = chord_data["transitions"][transition_name].get(current_role)
                if transition is None:
                    raise ValueError(
                        f"No {transition_name} choices for role {current_role!r} "
                        f"in chord type {matrix_type!r}."
                    )
                role_entries = transition["roles"]

            candidates = score_role_candidates(
                _role_probabilities(role_entries),
                root_pitch_class=chord.root_pitch_class,
                beat=beat,
                previous_midi=previous_midi,
                bass_range=bass_range,
                next_root_pitch_class=(
                    chords[bar_number].root_pitch_class
                    if use_cross_bar_rules
                    and beat == BEATS_PER_BAR
                    and bar_number < len(chords)
                    else None
                ),
                is_final_note=(
                    use_cross_bar_rules
                    and bar_number == len(chords)
                    and beat == BEATS_PER_BAR
                ),
            )
            selected = rng.choices(
                candidates,
                weights=[candidate.final_weight for candidate in candidates],
                k=1,
            )[0]
            current_role = selected.role
            generated_notes.append(BassNote(
                midi_note=selected.midi_note,
                bar_number=bar_number,
                beat=beat,
                duration_beats=QUARTER_NOTE_BEATS,
                chord_symbol=chord.symbol,
            ))
            decisions.append(GenerationDecision(
                bar_number=bar_number,
                beat=beat,
                chord_symbol=chord.symbol,
                previous_midi=previous_midi,
                next_root_pitch_class=(
                    chords[bar_number].root_pitch_class
                    if use_cross_bar_rules
                    and beat == BEATS_PER_BAR
                    and bar_number < len(chords)
                    else None
                ),
                is_final_note=(
                    use_cross_bar_rules
                    and bar_number == len(chords)
                    and beat == BEATS_PER_BAR
                ),
                selected_role=selected.role,
                selected_midi=selected.midi_note,
                candidates=candidates,
            ))
            previous_midi = selected.midi_note

    return generated_notes, decisions


def _choose_role(role_entries, rng):
    """Choose one role from count-and-probability entries."""
    roles = list(role_entries)
    probabilities = [role_entries[role]["probability"] for role in roles]
    if not roles or sum(probabilities) <= 0:
        raise ValueError("The transition matrix contains no usable role choices.")
    return rng.choices(roles, weights=probabilities, k=1)[0]


def generate_probability_based_bass_line(
    chords: Sequence[Chord],
    seed: Optional[int] = None,
    bass_range: BassRange = DEFAULT_BASS_RANGE,
    matrix_path: Path = DEFAULT_TRANSITION_MATRIX_PATH,
) -> list[BassNote]:
    """Generate a bass line from FiloBass role-transition probabilities.

    Every chord occupies one 4/4 bar. The first role comes from the chord
    type's starting distribution, and the next three roles come from the three
    beat-specific transition tables. The first concrete pitch is placed near
    G2; every later pitch uses the nearest in-range octave to the previous note.
    """
    if not chords:
        raise ValueError("A bass line requires at least one chord.")

    unsupported = [
        chord.symbol for chord in chords if chord.quality not in QUALITY_TO_MATRIX_TYPE
    ]
    if unsupported:
        raise ValueError(
            "The probability model does not support: " + ", ".join(unsupported)
        )

    with Path(matrix_path).open(encoding="utf-8") as matrix_file:
        matrices = json.load(matrix_file)

    rng = random.Random(seed)
    generated_notes: list[BassNote] = []
    previous_midi = None

    for bar_number, chord in enumerate(chords, start=1):
        matrix_type = QUALITY_TO_MATRIX_TYPE[chord.quality]
        chord_data = matrices["chord_types"][matrix_type]

        current_role = _choose_role(
            chord_data["starting_roles"]["roles"],
            rng,
        )
        bar_roles = [current_role]

        for beat in range(1, BEATS_PER_BAR):
            transition_name = f"beat_{beat}_to_{beat + 1}"
            transition = chord_data["transitions"][transition_name].get(current_role)
            if transition is None:
                raise ValueError(
                    f"No {transition_name} choices for role {current_role!r} "
                    f"in chord type {matrix_type!r}."
                )
            current_role = _choose_role(transition["roles"], rng)
            bar_roles.append(current_role)

        for beat, role in enumerate(bar_roles, start=1):
            pitch_class = (chord.root_pitch_class + ROLE_INTERVALS[role]) % 12
            reference_midi = (
                INITIAL_REFERENCE_MIDI if previous_midi is None else previous_midi
            )
            midi_note = choose_nearest_pitch(
                pitch_class,
                reference_midi,
                bass_range,
            )
            generated_notes.append(
                BassNote(
                    midi_note=midi_note,
                    bar_number=bar_number,
                    beat=beat,
                    duration_beats=QUARTER_NOTE_BEATS,
                    chord_symbol=chord.symbol,
                )
            )
            previous_midi = midi_note

    return generated_notes
