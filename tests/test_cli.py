"""End-to-end CLI tests for pose-angle-tracker."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from pose_angle_tracker.cli import main

SAMPLE_SESSION = Path(__file__).resolve().parent.parent / "examples" / "sample_squat_session.json"


class TestCLI(unittest.TestCase):
    def test_list_exercises(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["list-exercises"])
        self.assertEqual(code, 0)
        self.assertIn("squat", buf.getvalue())
        self.assertIn("bicep_curl", buf.getvalue())

    def test_analyze_sample_session_and_exports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            csv_out = tmp_path / "session.csv"
            json_out = tmp_path / "summary.json"
            md_out = tmp_path / "report.md"

            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(
                    [
                        "analyze",
                        str(SAMPLE_SESSION),
                        "--exercise",
                        "squat",
                        "--alpha",
                        "1.0",
                        "--format",
                        "json",
                        "--csv-out",
                        str(csv_out),
                        "--json-out",
                        str(json_out),
                        "--md-out",
                        str(md_out),
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["completed_reps"], 3)
            self.assertGreaterEqual(payload["warning_frames"], 1)
            self.assertTrue(csv_out.exists())
            self.assertTrue(json_out.exists())
            self.assertTrue(md_out.exists())
            self.assertIn("Session Report", md_out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
