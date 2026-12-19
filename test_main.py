import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent


class CliTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads((HERE / "demo.json").read_text())

    def run_raw(self, raw):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            path.write_text(raw)
            return subprocess.run([sys.executable, str(HERE / "main.py"), str(path)],
                                  capture_output=True, text=True, timeout=5)

    def run_fixture(self):
        return self.run_raw(json.dumps(self.fixture))

    def check_invalid(self, r):
        self.assertEqual(r.returncode, 2)
        self.assertFalse(r.stdout)
        self.assertNotIn("Traceback", r.stderr)

    def test_demo(self):
        r = self.run_fixture()
        self.assertEqual(r.returncode, 0)
        out = json.loads(r.stdout)
        self.assertEqual(out["wall_seconds"], 180)
        self.assertEqual(out["wall_union_seconds_by_state"],
                         {"agent_work": 120, "human_attention": 30, "waiting_for_human": 70})
        self.assertEqual(out["session_seconds_by_state"],
                         {"agent_work": 160, "human_attention": 40, "waiting_for_human": 110})

    def test_out_of_order(self):
        a = self.run_fixture()
        self.fixture["sessions"][0]["spans"].reverse()
        self.assertEqual(self.run_fixture().stdout, a.stdout)

    def test_gap_holds(self):
        self.fixture["sessions"][0]["spans"][0]["end"] = 49
        r = self.run_fixture()
        self.assertEqual(r.returncode, 1)
        self.assertEqual(json.loads(r.stdout)["unobserved_seconds_by_session"], {"local-search": 1})

    def test_empty_evidence_holds(self):
        self.fixture["sessions"][0]["spans"] = []
        r = self.run_fixture()
        self.assertEqual(r.returncode, 1)
        self.assertEqual(json.loads(r.stdout)["unobserved_seconds_by_session"], {"local-search": 180})

    def test_overlap_within_session(self):
        self.fixture["sessions"][0]["spans"][0]["end"] = 51
        self.check_invalid(self.run_fixture())

    def test_outside_session(self):
        self.fixture["sessions"][1]["spans"][-1]["end"] = 160
        self.check_invalid(self.run_fixture())

    def test_duplicate_sessions(self):
        self.fixture["sessions"].append(self.fixture["sessions"][0])
        self.check_invalid(self.run_fixture())

    def test_boolean(self):
        self.fixture["wall_seconds"] = True
        self.check_invalid(self.run_fixture())

    def test_dup_json(self):
        self.check_invalid(self.run_raw('{"wall_seconds":180,"wall_seconds":1,"sessions":[]}'))

    def test_deep_json(self):
        self.check_invalid(self.run_raw("[" * 3000 + "0" + "]" * 3000))

    def test_wrong_root(self):
        self.check_invalid(self.run_raw("[]"))

    def test_truncated_json(self):
        self.check_invalid(self.run_raw('{"wall_seconds":'))
