# SPDX-License-Identifier: MPL-2.0
import json
import subprocess
import sys
import unittest


class CLITests(unittest.TestCase):
    def run_cli(self, *args, data=None):
        return subprocess.run([sys.executable, "-m", "maverick_ai", *args],
                              input=data, capture_output=True, text=True)

    def test_native_loop(self):
        history = []
        for stage in ("perception", "interpretation", "critique", "refinement"):
            r = self.run_cli("next", "--text", "hello", "--task", "Analyze",
                             "--history", "-", data=json.dumps(history))
            self.assertEqual(r.returncode, 0, r.stderr)
            obj = json.loads(r.stdout)
            self.assertEqual(obj["type"], "stage")
            self.assertEqual(obj["stage"], stage)
            history.append({"round": obj["round"], "stage": stage,
                            "output": {"content": stage, "uncertainties": []}})
        r = self.run_cli("next", "--text", "hello", "--task", "Analyze",
                         "--history", "-", data=json.dumps(history))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["output"], "refinement")

    def test_missing_evidence(self):
        r = self.run_cli("next", "--task", "Analyze")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")


if __name__ == "__main__":
    unittest.main()
