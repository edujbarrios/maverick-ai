# SPDX-License-Identifier: MPL-2.0
"""Regression tests for the 0.1.1 patch."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from maverick_ai import Cognition, Evidence, OpenAIBackend, StageOutput
from maverick_ai.core import strict_json_loads
from maverick_ai.mcp_server import next_stage
from maverick_ai.session import load_json


class PatchTests(unittest.TestCase):
    def test_strict_json(self):
        for raw in ('{"content":"a","content":"b","uncertainties":[]}',
                    '{"content":"a","uncertainties":[],"x":NaN}',
                    '{"content":"a","uncertainties":[],"x":Infinity}',
                    "[" * 2000 + "]" * 2000):
            with self.subTest(raw=raw[:40]), self.assertRaises(ValueError):
                StageOutput.parse(raw)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "duplicate.json"
            p.write_text('{"stage":"perception","stage":"critique"}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_json(p)
        self.assertEqual(strict_json_loads('{"x":1}'), {"x": 1})

    def test_unicode(self):
        invalid = chr(0xD800)
        for action in (lambda: Evidence.text(invalid),
                       lambda: StageOutput(invalid),
                       lambda: StageOutput("ok", observations=(invalid,)),
                       lambda: Cognition().next_step(inputs=[Evidence.text("ok")], task=invalid)):
            with self.assertRaises(ValueError):
                action()

    def test_cli_bom_and_ascii(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "text.txt"
            path.write_text("percepción", encoding="utf-8-sig")
            command = [sys.executable, "-m", "maverick_ai", "next", "--task", "Analyze"]
            run = subprocess.run(command + ["--text-file", str(path)],
                                 env={**os.environ, "PYTHONIOENCODING": "ascii"},
                                 capture_output=True, check=True)
            self.assertEqual(json.loads(run.stdout)["inputs"][0]["value"], "percepción")
            run = subprocess.run(command + ["--text-file", d], capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(run.stdout, b"")
            run = subprocess.run(command + ["--text", "x"] * 13, capture_output=True)
            self.assertNotEqual(run.returncode, 0)

    def test_provider_bad_responses(self):
        create = Mock()
        client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
        with patch.dict(sys.modules, {"openai": SimpleNamespace(OpenAI=Mock(return_value=client))}):
            backend = OpenAIBackend("test", api_key="test-key")
            req = Cognition().next_step(inputs=[Evidence.text("report")], task="Analyze")
            for message in (None, SimpleNamespace(content="   "),
                            SimpleNamespace(content=[{}]),
                            SimpleNamespace(content='{"content":"ok","uncertainties":[]}', refusal="refused")):
                create.return_value = SimpleNamespace(choices=[SimpleNamespace(message=message)])
                with self.assertRaises(ValueError):
                    backend(req)
            for timeout in (True, "60", None):
                with self.assertRaises(ValueError):
                    OpenAIBackend("test", timeout=timeout)

    def test_mcp_invalid_records(self):
        with self.assertRaises(ValueError):
            next_stage("Analyze", [{"kind": "text", "value": "ok", "extra": 1}])
        with self.assertRaises(ValueError):
            next_stage("Analyze", [{"kind": "text", "value": "ok"}], history={})
