# SPDX-License-Identifier: MPL-2.0
import json
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from types import SimpleNamespace
from unittest.mock import patch, Mock

from maverick_ai import Cognition, Evidence, OpenAIBackend


class ProviderTests(unittest.TestCase):
    def test_multimodal_message_and_no_path_leak(self):
        call = Mock(return_value=SimpleNamespace(choices=[SimpleNamespace(
            message=SimpleNamespace(content='{"content":"ok","uncertainties":[]}'))],
            usage=SimpleNamespace(prompt_tokens=20, completion_tokens=5, total_tokens=25)))
        client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=call)))
        with patch.dict(sys.modules, {"openai": SimpleNamespace(OpenAI=Mock(return_value=client))}):
            backend = OpenAIBackend("test", api_key="test-key")
            with tempfile.TemporaryDirectory() as directory:
                image = Path(directory) / "scene.png"
                Image.new("RGB", (4, 4), "red").save(image)
                result = Cognition(backend).process(
                    inputs=[Evidence.image(image), Evidence.text("report")], task="Analyze")
                self.assertEqual(call.call_count, 4)
                messages = call.call_args.kwargs["messages"]
                content = messages[1]["content"]
                self.assertEqual(json.loads(content[0]["text"])["evidence"][1]["text"], "report")
                self.assertTrue(content[-1]["image_url"]["url"].startswith("data:image/png;base64,"))
                self.assertNotIn(str(image), json.dumps(messages))
                self.assertEqual(result.output, "ok")
                self.assertEqual(backend.last_usage, {"prompt_tokens": 20, "completion_tokens": 5, "total_tokens": 25})

    def test_incomplete_provider_response_rejected(self):
        client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=Mock())))
        with patch.dict(sys.modules, {"openai": SimpleNamespace(OpenAI=Mock(return_value=client))}):
            backend = OpenAIBackend("test", api_key="test-key")
            request = Cognition().next_step(inputs=[Evidence.text("report")], task="Analyze")
            for choices in ([], [SimpleNamespace(finish_reason="length",
                    message=SimpleNamespace(content='{"content":"partial","uncertainties":[]}'))]):
                client.chat.completions.create.return_value = SimpleNamespace(choices=choices)
                with self.assertRaises(ValueError):
                    backend(request)
            for timeout in (float("nan"), float("inf"), 0):
                with self.assertRaises(ValueError):
                    OpenAIBackend("test", timeout=timeout)
