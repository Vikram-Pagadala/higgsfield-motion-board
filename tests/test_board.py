import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from motion_board import FRAMINGS, PACES, InvalidBoard, validate, cards, as_text, read_board

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples" / "coastal.json"
RAILWAY = ROOT / "examples" / "railway.json"


class MotionBoardTests(unittest.TestCase):
    def setUp(self):
        self.board = json.loads(FIXTURE.read_text())

    def check_failure(self, match, transform):
        transform(self.board)
        with self.assertRaisesRegex(InvalidBoard, match):
            validate(self.board)

    def test_order_and_prompt_contents(self):
        title, rows = validate(self.board)
        result = cards(rows)
        self.assertEqual(title, "Coastal pottery studio")
        self.assertEqual([r["id"] for r in result], ["arrival", "wheel", "finish"])
        self.assertEqual([r["order"] for r in result], [1, 2, 3])
        self.assertIn("wide framing, locked at courtyard entrance", result[0]["prompt"])
        self.assertIn("close-up framing, dolly motion at a slow pace", result[1]["prompt"])
        self.assertIn("orbit motion", result[2]["prompt"])

    def test_locked_must_not_move(self):
        self.check_failure("locked shot", lambda p: p["shots"][0].update(end="table"))

    def test_locked_must_be_still(self):
        self.check_failure("locked shot", lambda p: p["shots"][0].update(pace="slow"))

    def test_moving_cannot_be_still(self):
        self.check_failure("cannot have still", lambda p: p["shots"][1].update(pace="still"))

    def test_distinct_endpoints(self):
        self.check_failure("distinct start/end", lambda p: p["shots"][1].update(end="edge of the workbench"))

    def test_loop_allowed(self):
        _, rows = validate(self.board)
        self.assertEqual(rows[2]["start"], rows[2]["end"])

    def test_invalid_framing(self):
        self.check_failure("framing", lambda p: p["shots"][0].update(framing="unknown"))

    def test_invalid_motion(self):
        self.check_failure("movement", lambda p: p["shots"][0].update(movement="unsupported"))

    def test_invalid_pace(self):
        self.check_failure("pace", lambda p: p["shots"][0].update(pace="maybe"))

    def test_empty_action(self):
        self.check_failure("non-empty", lambda p: p["shots"][0].update(action="  "))

    def test_control_characters(self):
        self.check_failure("control characters", lambda p: p["shots"][0].update(action="first\nsecond"))

    def test_duplicate_id(self):
        self.check_failure("duplicate shot ID", lambda p: p["shots"][1].update(id="arrival"))

    def test_unknown_setting(self):
        self.check_failure("unknown", lambda p: p["shots"][0].update(model="not a provider setting"))

    def test_text_copy_ready(self):
        title, rows = validate(self.board)
        output = as_text(title, cards(rows))
        self.assertIn("Shot 01 [arrival]\nA ceramic workshop:", output)
        self.assertLess(output.index("[arrival]"), output.index("[wheel]"))

    def test_unicode_preserved(self):
        p = copy.deepcopy(self.board)
        p["shots"][0]["subject"] = "Cerámica"
        _, rows = validate(p)
        self.assertIn("Cerámica", cards(rows)[0]["prompt"])

    def run_cli(self, *args, fixture=FIXTURE):
        return subprocess.run([sys.executable, str(ROOT / "motion_board.py"), str(fixture), *args],
                              capture_output=True, text=True)

    def test_glossary_examples_cover_all_framings_and_paces(self):
        _, rows = validate(read_board(RAILWAY))
        self.assertEqual({row["framing"] for row in rows}, FRAMINGS)
        self.assertEqual({row["pace"] for row in rows}, PACES)

    def test_glossary_cli_examples(self):
        check = self.run_cli("--check-only", fixture=RAILWAY)
        self.assertEqual((check.returncode, check.stdout), (0, "Valid: 5 shots\n"))
        run = self.run_cli("--shot", "signal", fixture=RAILWAY)
        self.assertEqual(run.returncode, 0)
        self.assertTrue(run.stdout.startswith("Shot 04 [signal]\n"))
        self.assertIn("close-up framing, tilt motion at a fast pace", run.stdout)

    def test_cli_json(self):
        run = self.run_cli("--format", "json")
        self.assertEqual(run.returncode, 0)
        self.assertEqual(len(json.loads(run.stdout)["cards"]), 3)

    def test_cli_shot_text(self):
        title, rows = validate(self.board)
        full = self.run_cli()
        self.assertEqual(full.returncode, 0)
        self.assertEqual(full.stdout, as_text(title, cards(rows)))
        run = self.run_cli("--shot", "wheel")
        self.assertEqual(run.returncode, 0)
        self.assertEqual(run.stdout, "Shot 02 [wheel]\n" + cards(rows)[1]["prompt"] + "\n")

    def test_cli_shot_json(self):
        title, rows = validate(self.board)
        run = self.run_cli("--shot", "wheel", "--format", "json")
        self.assertEqual(run.returncode, 0)
        self.assertEqual(json.loads(run.stdout), {"title": title, "cards": [cards(rows)[1]]})

    def test_cli_invalid_shot(self):
        run = self.run_cli("--shot", "missing")
        self.assertEqual(run.returncode, 1)
        self.assertEqual(run.stdout, "")
        self.assertIn("unknown shot ID", run.stderr)
        self.assertEqual(self.run_cli("--shot").returncode, 2)
        self.assertEqual(self.run_cli("--shot", "wheel", "--check-only").returncode, 2)

    def test_cli_check(self):
        run = self.run_cli("--check-only")
        self.assertEqual((run.returncode, run.stdout), (0, "Valid: 3 shots\n"))

    def test_cli_invalid_and_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "bad.json"
            for present in (True, False):
                if present:
                    path.write_text('{"title":"x","title":"y"}')
                else:
                    path.unlink()
                run = subprocess.run([sys.executable, str(ROOT / "motion_board.py"), str(path)],
                                     capture_output=True, text=True)
                self.assertEqual(run.returncode, 1)
                self.assertEqual(run.stdout, "")
                self.assertIn("Invalid:", run.stderr)


if __name__ == "__main__":
    unittest.main()
