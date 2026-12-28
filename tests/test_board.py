import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from motion_board import InvalidBoard, validate, cards, as_text

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples" / "coastal.json"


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

    def run_cli(self, *args, board=FIXTURE):
        return subprocess.run([sys.executable, str(ROOT / "motion_board.py"), str(board), *args],
                              capture_output=True, text=True)

    def test_cli_shot_text(self):
        run = self.run_cli("--shot", "wheel")
        self.assertEqual(run.returncode, 0, run.stderr)
        _, rows = validate(self.board)
        self.assertEqual(run.stdout, f"Shot 02 [wheel]\n{cards(rows)[1]['prompt']}\n")

    def test_cli_shot_json(self):
        run = self.run_cli("--shot", "finish", "--format", "json")
        self.assertEqual(run.returncode, 0, run.stderr)
        title, rows = validate(self.board)
        self.assertEqual(json.loads(run.stdout), {"title": title, "cards": [cards(rows)[2]]})

    def test_cli_unknown_shot(self):
        for options in ([], ["--format", "json"], ["--check-only"]):
            with self.subTest(options=options):
                run = self.run_cli("--shot", "Wheel", *options)
                self.assertEqual((run.returncode, run.stdout), (1, ""))
                self.assertIn("unknown shot ID", run.stderr)

    def test_cli_shot_requires_id(self):
        run = self.run_cli("--shot")
        self.assertEqual((run.returncode, run.stdout), (2, ""))

    def test_cli_shot_validates_whole_board(self):
        self.board["shots"][2]["pace"] = "still"
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "board.json"
            path.write_text(json.dumps(self.board))
            run = self.run_cli("--shot", "arrival", board=path)
        self.assertEqual((run.returncode, run.stdout), (1, ""))
        self.assertIn("shots[2]", run.stderr)

    def test_cli_check_selected_shot(self):
        run = self.run_cli("--check-only", "--shot", "wheel")
        self.assertEqual((run.returncode, run.stdout), (0, "Valid: 3 shots\n"))

    def test_cli_default_text(self):
        run = self.run_cli()
        title, rows = validate(self.board)
        self.assertEqual((run.returncode, run.stdout), (0, as_text(title, cards(rows))))

    def test_cli_json(self):
        run = self.run_cli("--format", "json")
        self.assertEqual(run.returncode, 0)
        self.assertEqual(len(json.loads(run.stdout)["cards"]), 3)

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
                run = self.run_cli(board=path)
                self.assertEqual(run.returncode, 1)
                self.assertEqual(run.stdout, "")
                self.assertIn("Invalid:", run.stderr)


if __name__ == "__main__":
    unittest.main()
