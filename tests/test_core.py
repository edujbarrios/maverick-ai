# SPDX-License-Identifier: MPL-2.0
import json
import tempfile
import unittest
from pathlib import Path

from maverick_ai import Cognition, CognitiveResult, Evidence, StageOutput
from maverick_ai.prompts import STAGES


class CognitionTests(unittest.TestCase):
    def test_rounds_preserve_evidence_and_trace(self):
        requests = []
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "scene.png"
            # The core checks paths and sizes, not image decoding.
            image.write_bytes(b"test fixture")
            inputs = [Evidence.text("A report"), Evidence.image(image)]
            def backend(request):
                requests.append(request)
                return {"content": request.stage, "uncertainties": ["unknown"]}
            result = Cognition(backend, rounds=2).process(inputs=inputs, task="Analyze")
        self.assertEqual([r.stage for r in requests], list(STAGES) * 2)
        self.assertTrue(all(r.inputs == tuple(inputs) for r in requests))
        self.assertEqual(requests[4].context[0].stage, "refinement")
        self.assertEqual(result.output, "refinement")
        self.assertEqual(result.observations, "perception")
        self.assertEqual(result.uncertainties, ("unknown",))
        self.assertEqual(len(result.trace), 8)
        json.dumps(result.to_dict())

    def test_native_handoff(self):
        engine = Cognition()
        history = []
        for stage in STAGES:
            step = engine.next_step(inputs=[Evidence.text("hello")], task="Analyze", history=history)
            self.assertEqual(step.stage, stage)
            history.append({"round": step.round, "stage": stage,
                            "output": {"content": stage, "uncertainties": []}})
        result = engine.next_step(inputs=[Evidence.text("hello")], task="Analyze", history=history)
        self.assertIsInstance(result, CognitiveResult)
        self.assertEqual(result.output, "refinement")

    def test_independent_backends(self):
        calls = []
        def backend(name):
            def run(request):
                calls.append(name)
                return StageOutput(name)
            return run
        result = Cognition({stage: backend(stage) for stage in STAGES}).process(
            inputs=[Evidence.text("x")], task="Analyze")
        self.assertEqual(calls, list(STAGES))
        self.assertEqual(result.output, "refinement")

    def test_invalid_inputs(self):
        for rounds in (0, 4, True, 1.5):
            with self.assertRaises(ValueError):
                Cognition(rounds=rounds)
        with self.assertRaises(ValueError):
            Evidence("audio", "sound.wav")
        with self.assertRaises(ValueError):
            Evidence.image("missing.png")
        with self.assertRaises(ValueError):
            StageOutput.parse({"content": "x", "uncertainties": "bad"})
        with self.assertRaises(ValueError):
            Cognition().next_step(inputs=[Evidence.text("x")], task="x",
                history=[{"round": 1, "stage": "critique",
                          "output": {"content": "x", "uncertainties": []}}])
        with self.assertRaises(ValueError):
            Cognition().next_step(inputs=[], task="x")
        with self.assertRaises(ValueError):
            Cognition().process(inputs=[Evidence.text("x")], task="x")


if __name__ == "__main__":
    unittest.main()
