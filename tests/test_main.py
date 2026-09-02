"""Tests for command-line input helpers in the demonstration entry point."""

import io
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

import main as app


class MainInputTests(unittest.TestCase):
    def test_direct_progression_overrides_default_example(self) -> None:
        arguments = app.build_argument_parser().parse_args(
            ["--progression", "Am7 | D7 | Gmaj7", "--seed", "7"]
        )

        self.assertEqual(app.load_progression_text(arguments), "Am7 | D7 | Gmaj7")
        self.assertEqual(arguments.seed, 7)

    def test_load_one_line_utf8_input_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "progression.txt"
            input_path.write_text("  Dm7 | G7 | Cmaj7  \n", encoding="utf-8")
            arguments = app.build_argument_parser().parse_args(
                ["--input", str(input_path)]
            )

            self.assertEqual(app.load_progression_text(arguments), "Dm7 | G7 | Cmaj7")

    def test_reject_empty_or_multiline_input_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            empty_path = Path(temporary_directory) / "empty.txt"
            empty_path.write_text("\n", encoding="utf-8")
            multiline_path = Path(temporary_directory) / "multiple.txt"
            multiline_path.write_text("Dm7 | G7\nCmaj7\n", encoding="utf-8")

            for input_path, expected_message in (
                (empty_path, "must contain one"),
                (multiline_path, "exactly one"),
            ):
                with self.subTest(input_path=input_path):
                    arguments = app.build_argument_parser().parse_args(
                        ["--input", str(input_path)]
                    )
                    with self.assertRaisesRegex(ValueError, expected_message):
                        app.load_progression_text(arguments)

    def test_reject_missing_input_file(self) -> None:
        arguments = app.build_argument_parser().parse_args(
            ["--input", "does-not-exist.txt"]
        )

        with self.assertRaisesRegex(ValueError, "Could not read input file"):
            app.load_progression_text(arguments)

    def test_reject_conflicting_input_sources(self) -> None:
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                app.build_argument_parser().parse_args(
                    ["--progression", "Dm7", "--input", "examples/ii_v_i.txt"]
                )

    def test_output_paths_include_timestamp_seed_and_version_names(self) -> None:
        paths = app.output_paths(2026, run_timestamp="20260901_143000")

        self.assertEqual(paths["v0"].parent.name, "20260901_143000_seed_2026")
        self.assertEqual(paths["v0"].name, "v0_uniform_random.mid")
        self.assertEqual(
            paths["v21_trace"].name,
            "v2_1_approach_and_resolution_trace.json",
        )


if __name__ == "__main__":
    unittest.main()
