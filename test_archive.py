"""Offline regression checks. No controller, network, or external process is needed."""
import csv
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

    def test_box_records_and_log_matches(self):
        files = sorted((ROOT / "D1_Run_Box/runs").glob("P*/run.json"))
        self.assertEqual(len(files), 6)
        for path in files:
            record = json.loads(path.read_text())
            trial = record["trial"]
            lines = (path.parent / record["dog_log"]).read_text().splitlines()
            answers = [] if trial == "P61" else ["SKIP"]
            if record["route"] == "TwoMiddle":
                answers.append("1")
            answers.extend(["GO", str(record["contact"]), "", "", ""])
            result, rows = self.replay(self.day6, trial, lines, answers, 0)
            self.assertEqual(result, 0)
            self.assertEqual(len(rows), 1)
            for key in ("route", "status", "dog_rec", "robot_est_x_cm", "robot_est_y_cm",
                        "contact", "steps", "box_cm", "start_pose", "controller_sha256"):
                self.assertEqual(rows[0][key], record[key], (trial, key))

    def test_summaries_and_telemetry(self):
        for root, first, last, samples, events in [
            (ROOT, 47, 60, 44387, 676),
            (ROOT / "D1_Run_Box", 61, 66, 22445, 408),
        ]:
            with (root / "runs/results.csv").open(encoding="utf-8-sig", newline="") as f:
                summary = list(csv.DictReader(f))
            expected = [f"P{i}" for i in range(first, last + 1)]
            self.assertEqual(sorted(r["trial"] for r in summary), expected)
            total = lines = 0
            for row in summary:
                folder = root / "runs" / row["folder"]
                record = json.loads((folder / "run.json").read_text())
                self.assertEqual(row, {k: str(record[k]) for k in row})
                log = (folder / record["dog_log"]).read_text().splitlines()
                self.assertIn(" -> ".join(record["steps"].split()), log[0])
                self.assertTrue(log[-2].endswith("/" + record["dog_rec"]))
                self.assertEqual(log[-1], "exit=" + row["exit_code"])
                self.assertTrue(any(line.endswith(" Hold 30 s") for line in log))
                self.assertTrue(any(" Prone confirmed " in line for line in log))
                self.assertEqual(sum(" Timing " in line for line in log),
                                 1 + sum(not v.startswith("pause=") for v in record["steps"].split()))
                lines += len(log)
                with (folder / record["dog_rec"]).open(newline="") as f:
                    reader = csv.DictReader(f)
                    self.assertEqual(reader.fieldnames[0], "t")
                    count = sum(1 for _ in reader)
                self.assertGreater(count, 0)
                total += count
            self.assertEqual((total, lines), (samples, events))

    def test_route_versions_and_choices(self):
        old = load(ROOT / "D1_Run_Box/backup_20261223_left_detour/d1run.py")
        self.assertEqual(old.ROUTES["Two"], self.day6.ROUTES["TwoLeft"])
        self.assertEqual(old.ROUTES["One"], self.day6.ROUTES["One"])
        self.assertNotEqual(old.ROUTES["Two"], self.day6.ROUTES["TwoMiddle"])
        latest = [{"trial": "P62", "route": "TwoMiddle", "status": "COMPLETED"}]
        for answer, history, expected in [
            ("", [], None), ("1", [], "TwoMiddle"), ("2", [], "TwoLeft"),
            ("", latest, "TwoMiddle"), ("2", latest, "TwoLeft"),
        ]:
            with patch.object(self.day6, "ask", return_value=answer), patch.object(self.day6, "say"):
                self.assertEqual(self.day6.choose(history), expected)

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
