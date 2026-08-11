"""Export generated bass notes as a Standard MIDI File."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence, Union

import mido

from .generator import BassNote


DEFAULT_BPM = 120
DEFAULT_VELOCITY = 80
DEFAULT_TICKS_PER_BEAT = 480

# General MIDI program numbers are zero-based in MIDI messages. Program 32 is
# therefore GM instrument 33, Acoustic Bass.
ACOUSTIC_BASS_PROGRAM = 32


def _validate_export_settings(
    bpm: float,
    velocity: int,
    program: int,
    ticks_per_beat: int,
) -> None:
    if not isinstance(bpm, (int, float)) or bpm <= 0:
        raise ValueError("BPM must be a positive number.")
    if not isinstance(velocity, int) or not 1 <= velocity <= 127:
        raise ValueError("MIDI velocity must be between 1 and 127.")
    if not isinstance(program, int) or not 0 <= program <= 127:
        raise ValueError("A MIDI program must be between 0 and 127.")
    if not isinstance(ticks_per_beat, int) or ticks_per_beat <= 0:
        raise ValueError("Ticks per beat must be positive.")


def export_bass_line_to_midi(
    notes: Sequence[BassNote],
    output_path: Union[str, Path],
    bpm: float = DEFAULT_BPM,
    velocity: int = DEFAULT_VELOCITY,
    program: int = ACOUSTIC_BASS_PROGRAM,
    ticks_per_beat: int = DEFAULT_TICKS_PER_BEAT,
) -> Path:
    """Save a bass line as MIDI and return the saved file path."""
    if not notes:
        raise ValueError("Cannot export an empty bass line.")
    _validate_export_settings(bpm, velocity, program, ticks_per_beat)

    midi_file = mido.MidiFile(type=0, ticks_per_beat=ticks_per_beat)
    track = mido.MidiTrack()
    midi_file.tracks.append(track)

    track.append(mido.MetaMessage("track_name", name="Walking Bass", time=0))
    track.append(
        mido.MetaMessage(
            "time_signature",
            numerator=4,
            denominator=4,
            time=0,
        )
    )
    track.append(
        mido.MetaMessage(
            "set_tempo",
            tempo=mido.bpm2tempo(bpm),
            time=0,
        )
    )
    track.append(mido.Message("program_change", program=program, time=0))

    for note in notes:
        if note.duration_beats <= 0:
            raise ValueError("Every bass note must have a positive duration.")

        duration_ticks = round(note.duration_beats * ticks_per_beat)
        if duration_ticks <= 0:
            raise ValueError("A bass note duration is too short for MIDI resolution.")

        # Delta time 0 starts this note immediately after the preceding note.
        # The note_off delta carries its duration, keeping the line monophonic.
        track.append(
            mido.Message(
                "note_on",
                note=note.midi_note,
                velocity=velocity,
                time=0,
            )
        )
        track.append(
            mido.Message(
                "note_off",
                note=note.midi_note,
                velocity=0,
                time=duration_ticks,
            )
        )

    destination = Path(output_path).expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    midi_file.save(destination)
    return destination
