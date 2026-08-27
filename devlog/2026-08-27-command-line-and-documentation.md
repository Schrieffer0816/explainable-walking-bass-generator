# 2026-08-27 — Command-line input and repository documentation

## Goal

Turn the fixed demonstration into a small, reproducible command-line tool and
bring the README in line with the implemented V0 through V2.1 project.

## Command-line changes

- `main.py --progression "Dm7 | G7 | Cmaj7" --seed 7` accepts a direct
  bar-separated progression.
- `main.py --input examples/ii_v_i.txt --seed 2026` reads one non-empty UTF-8
  progression line from a file.
- The two input sources are mutually exclusive. Empty, multi-line, and missing
  input files return readable errors.
- Output filenames incorporate the selected seed, so repeated demonstrations
  do not overwrite results from another seed.

## Documentation changes

The README now describes the actual generator versions, installation, command-
line usage, local outputs, fixed comparison experiment, FiloBass method, scope,
and known limitations. It does not claim that the small comparison sample is a
complete measure of musical quality.

## Verification

The full test suite, direct command-line input, file input, and the comparison
script were run successfully after the change.
