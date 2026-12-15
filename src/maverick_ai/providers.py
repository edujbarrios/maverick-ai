# SPDX-License-Identifier: MPL-2.0
"""Optional OpenAI-compatible provider. Imported without requiring the SDK."""
from __future__ import annotations

import base64
import json
import math
from dataclasses import asdict
from pathlib import Path

from .core import IMAGE_TYPES, StageRequest, read_image


class OpenAIBackend:
    """Send evidence to an explicitly configured chat-completions provider.

    Uses OPENAI_API_KEY and OPENAI_BASE_URL when not set explicitly.
    The chosen model must support all supplied modalities and JSON mode if used.
    """

    def __init__(self, model: str, *, api_key: str | None = None,
                 base_url: str | None = None, timeout: float = 60,
                 max_tokens: int = 1500, json_mode: bool = True) -> None:
        if (not isinstance(model, str) or not model.strip()
                or type(max_tokens) is not int or max_tokens < 1
                or isinstance(timeout, bool) or not isinstance(timeout, (int, float))
                or not math.isfinite(timeout) or timeout <= 0):
            raise ValueError("Provide a model and positive timeout/max_tokens")
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError('Install the provider extra: pip install "maverick-ai[openai]"') from exc
        self.client = OpenAI(api_key=api_key, base_url=base_url,
                             timeout=timeout, max_retries=0)
        self.model = model
        self.max_tokens = max_tokens
        self.json_mode = json_mode
        self.last_usage: dict[str, int] | None = None

    def __call__(self, request: StageRequest) -> str:
        self.last_usage = None
        manifest = [{"id": i, "kind": item.kind,
                     **({"text": item.value} if item.kind == "text" else {})}
                    for i, item in enumerate(request.inputs, 1)]
        content: list[dict] = [{"type": "text", "text": json.dumps({
            "task": request.task, "stage": request.stage, "round": request.round,
            "evidence": manifest, "previous_outputs": [asdict(r) for r in request.context],
        }, ensure_ascii=False)}]
        for i, item in enumerate(request.inputs, 1):
            if item.kind == "image":
                path = Path(item.value)
                data = read_image(path)
                mime = IMAGE_TYPES[path.suffix.lower()]
                encoded = base64.b64encode(data).decode("ascii")
                content.extend([
                    {"type": "text", "text": f"Image input {i}:"},
                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{encoded}"}},
                ])
        user_content: str | list[dict] = content if len(content) > 1 else content[0]["text"]
        options = {"response_format": {"type": "json_object"}} if self.json_mode else {}
        response = self.client.chat.completions.create(
            model=self.model, max_tokens=self.max_tokens,
            messages=[{"role": "system", "content": request.system_prompt},
                      {"role": "user", "content": user_content}], **options,
        )
        usage = getattr(response, "usage", None)
        if usage is not None:
            measured: dict[str, int] = {}
            for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
                value = getattr(usage, key, None)
                if type(value) is int and value >= 0:
                    measured[key] = value
            if len(measured) == 3:
                self.last_usage = measured
        if not response.choices:
            raise ValueError("Provider returned no choices")
        choice = response.choices[0]
        if getattr(choice, "finish_reason", None) in ("length", "content_filter", "tool_calls", "function_call"):
            raise ValueError("Provider did not finish a complete cognitive response")
        message = getattr(choice, "message", None)
        if getattr(message, "refusal", None):
            raise ValueError("Provider refused the cognitive response")
        output = getattr(message, "content", None)
        if not isinstance(output, str) or not output.strip():
            raise ValueError("Provider returned no stage content")
        return output
