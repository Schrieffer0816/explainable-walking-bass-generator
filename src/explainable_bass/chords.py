"""Small, deliberately simple chord-progression helpers for the first milestone."""

from __future__ import annotations


def parse_progression(text: str) -> list[str]:
    """Parse a bar-separated chord progression into non-empty chord symbols."""
    chords = [item.strip() for item in text.split("|") if item.strip()]
    if not chords:
        raise ValueError("A chord progression must contain at least one chord symbol.")
    return chords


def format_progression(chords: list[str]) -> str:
    """Format chord symbols consistently for command-line output."""
    return " | ".join(chords)
