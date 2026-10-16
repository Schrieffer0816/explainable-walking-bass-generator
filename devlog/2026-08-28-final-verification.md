# 2026-08-28 — Final verification

## Scope

This verification checks that the committed project can be installed and run without relying on the original development virtual environment. It does not add new generation rules or modify the algorithms.

## Clean-environment checks completed

- Created a temporary Python 3.12 virtual environment and installed `requirements.txt`.
- Ran `python -m unittest discover -s tests -v`: 48 tests passed.
- Ran the default command: `python main.py`.
- Ran direct input: `python main.py --progression "Dm7 | G7 | Cmaj7" --seed 7`.
- Ran file input: `python main.py --input examples/ii_v_i.txt --seed 2026`.
- Ran `python scripts/compare_all_versions.py` and confirmed that the report contains the expected progression, seeds, and V0 through V2.1 results.

## Output checks completed

- Each command-line run produced four MIDI files and two V2 trace JSON files.
- The checked seed-7 MIDI files each contain 12 notes in 4/4 at 120 BPM; their traces contain 12 beat decisions.
- The checked seed-2026 MIDI files each contain 12 notes at 480 ticks per beat; their traces contain 12 beat decisions.

## Manual listening boundary

The automated checks confirm MIDI structure, not artistic quality.
