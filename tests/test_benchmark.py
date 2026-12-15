# SPDX-License-Identifier: MPL-2.0
"""Exercise the benchmark report without sending evidence or spending tokens."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class BenchmarkTests(unittest.TestCase):
    def test_repeated_trials_and_summary_with_mock_backend(self):
        path = Path(__file__).resolve().parents[1] / "benchmarks" / "run.py"
        spec = importlib.util.spec_from_file_location("maverick_benchmark", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        class FakeBackend:
            def __init__(self, *args, **kwargs):
                self.last_usage = None

            def __call__(self, request):
                self.last_usage = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
                return {"content": "no", "uncertainties": []}

        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "results.json"
            args = ["run.py", "--confirm-provider", "--model", "mock",
                    "--repeats", "2", "--output", str(output),
                    "--input-usd-per-million", "1", "--output-usd-per-million", "2"]
            with patch.object(module, "OpenAIBackend", FakeBackend), patch("sys.argv", args):
                module.main()
            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(report["repeats"], 2)
            self.assertEqual(len(report["results"]), 54)
            self.assertEqual(report["summary"]["maverick"]["calls"], 72)
            self.assertEqual(report["summary"]["maverick"]["total_tokens"], 1080)
            self.assertAlmostEqual(report["summary"]["single"]["estimated_cost_usd"], 0.00036)
            self.assertTrue(all(0 <= row["accuracy"] <= 1 for row in report["summary"].values()))
