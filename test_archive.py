"""Offline regression checks. No controller, network, or external process is needed."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from contextlib import ExitStack

ROOT = Path(__file__).resolve().parent


def load(path):
    spec = importlib.util.spec_from_file_location("archive", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        blocked = AssertionError("No external processes in tests")
        self.stack.enter_context(patch("subprocess.Popen", side_effect=blocked))
        self.stack.enter_context(patch("signal.signal"))
        self.day5 = load(ROOT / "d1run.py")
        self.day6 = load(ROOT / "D1_Run_Box" / "d1run.py")

    def replay(self, program, trial, lines, answers, code):
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            mocks = {}
            for name in ("connect", "dog", "follow", "ask", "flush_keys", "big", "say", "stop"):
                mocks[name] = stack.enter_context(patch.object(program, name))
            stack.enter_context(patch.object(program, "RUNS", Path(tmp)))
            mocks["dog"].side_effect = [(0, program.SHA), (0, "ok"), (0, ""), (0, "started"),
                                        (0, b"mock log"), (0, b"mock trace")]
            mocks["ask"].side_effect = answers
            mocks["follow"].return_value = code, lines, False
            result = program.run(trial)
            return result, program.load()

    def test_declining_start_creates_no_record(self):
        for program, trial in ((self.day5, "P47"), (self.day6, "P61")):
            for answer in ("", "yes", "go"):
                self.assertEqual(self.replay(program, trial, [], [answer], 0), (1, []))

    def test_recorded_positions_and_filenames(self):
        files = sorted((ROOT / "runs").glob("P*/run.json"))
        self.assertEqual(len(files), 14)
        for path in files:
            record = json.loads(path.read_text())
            lines = (path.parent / record["dog_log"]).read_text().splitlines()
            trial = record["trial"]
            answers = ([] if trial == "P47" else ["SKIP"]) + ["GO", "", "", "", "no", "", ""]
            result, rows = self.replay(self.day5, trial, lines, answers, 0)
            self.assertEqual(result, 0)
            self.assertEqual(len(rows), 1)
            for key in ["dog_rec", "robot_est_x_cm", "robot_est_y_cm", "status", "route", "steps"]:
                self.assertEqual(rows[0][key], record[key], (trial, key))

    def test_failed_stand_and_abort_remain_distinct(self):
        fields = self.day6.LOG_LABELS
        event = " 9.83 " + fields["stand"]
        for lines, expected in (([event], "ABORTED"), ([event, fields["stand_failed"]], "NOT_STARTED")):
            _, rows = self.replay(self.day6, "P61", lines, ["GO", "yes", ""], 3)
            self.assertEqual(rows[0]["status"], expected)
            if expected == "ABORTED":
                self.assertEqual(rows[0]["contact"], 1)


if __name__ == "__main__":
    unittest.main()
