# SPDX-License-Identifier: MPL-2.0
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator

from maverick_ai import Evidence, StageOutput, __version__
from maverick_ai.discovery import capabilities, schema
from maverick_ai.session import advance, current, start, write_new


class DiscoveryTests(unittest.TestCase):
    def test_cli_discovery_and_contract(self):
        for args, expected in (
            (["describe"], capabilities()),
            (["schema", "stage-record"], schema("stage-record")),
            (["schema", "stage-output"], schema("stage-output")),
        ):
            run = subprocess.run([sys.executable, "-m", "maverick_ai", *args],
                                 capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(run.stdout), expected)
        self.assertEqual(capabilities()["version"], __version__)
        self.assertEqual(capabilities()["installation"]["command"], "python -m pip install maverick-ai")
        for name in ("stage-record", "stage-output"):
            Draft202012Validator.check_schema(schema(name))
        valid = {"content": "observed", "uncertainties": [], "evidence_refs": [1]}
        validator = Draft202012Validator(schema("stage-output"))
        self.assertTrue(validator.is_valid(valid))
        self.assertEqual(StageOutput.parse(valid).evidence_refs, (1,))
        for invalid in ({"content": " ", "uncertainties": []},
                        {"content": "x", "uncertainties": "bad"},
                        {"content": "x", "uncertainties": [], "evidence_refs": [True]},
                        {"content": "x", "uncertainties": [], "unknown": 1}):
            self.assertFalse(validator.is_valid(invalid))
            with self.assertRaises(ValueError):
                StageOutput.parse(invalid)

    def test_session_lock_and_bounded_write(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / "analysis.json"
            start(path, inputs=[Evidence.text("report")], task="Analyze")
            original = path.read_bytes()
            lock = root / ".analysis.json.lock"
            lock.touch()
            response = {"round": 1, "stage": "perception",
                        "output": {"content": "report", "uncertainties": []}}
            with self.assertRaises(FileExistsError):
                advance(path, response)
            self.assertEqual(path.read_bytes(), original)
            lock.unlink()
            with patch("maverick_ai.session.MAX_JSON_BYTES", len(original)):
                with self.assertRaises(ValueError):
                    advance(path, response)
            self.assertFalse(lock.exists())
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(current(path).stage, "perception")
            self.assertEqual(advance(path, response).stage, "interpretation")
            self.assertFalse(lock.exists())
            with patch("maverick_ai.session.MAX_JSON_BYTES", 1):
                with self.assertRaises(ValueError):
                    write_new(root / "too-big.json", {"data": "large"})
            self.assertFalse((root / "too-big.json").exists())

    def test_symlink_session_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / "analysis.json"
            start(path, inputs=[Evidence.text("report")], task="Analyze")
            link = root / "link.json"
            try:
                link.symlink_to(path)
            except (OSError, NotImplementedError):
                self.skipTest("Symlinks unavailable")
            with self.assertRaises(ValueError):
                current(link)

    def test_oversized_stage_json(self):
        with self.assertRaises(ValueError):
            StageOutput.parse(" " * 1_000_001)
