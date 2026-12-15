# SPDX-License-Identifier: MPL-2.0
"""Provider-independent cognitive loop with an explicit, serializable trace."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Mapping, Sequence

from .prompts import COMMON, PROMPTS, STAGES

IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg",
               ".jpeg": "image/jpeg", ".webp": "image/webp"}
MAX_IMAGE_BYTES = 20 * 1024 * 1024


@dataclass(frozen=True)
class Evidence:
    """Text or a local image path. No network fetching is performed."""

    kind: str
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip():
            raise ValueError("Evidence must contain a non-empty string")
        if self.kind == "image":
            path = Path(self.value).expanduser().resolve()
            if path.suffix.lower() not in IMAGE_TYPES or not path.is_file():
                raise ValueError("Image must be a local PNG, JPEG or WebP file")
            if not 0 < path.stat().st_size <= MAX_IMAGE_BYTES:
                raise ValueError("Image must be non-empty and at most 20 MiB")
            object.__setattr__(self, "value", str(path))
        elif self.kind != "text":
            raise ValueError("Supported evidence kinds: text, image")

    @classmethod
    def text(cls, value: str) -> Evidence:
        return cls("text", value)

    @classmethod
    def image(cls, path: str | Path) -> Evidence:
        return cls("image", str(path))


@dataclass(frozen=True)
class StageOutput:
    content: str
    uncertainties: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.content, str) or not self.content.strip():
            raise ValueError("Stage content must be non-empty text")
        if not isinstance(self.uncertainties, (tuple, list)) or not all(
            isinstance(item, str) and item.strip() for item in self.uncertainties
        ):
            raise ValueError("Uncertainties must be a list of non-empty strings")
        object.__setattr__(self, "uncertainties", tuple(self.uncertainties))

    @classmethod
    def parse(cls, raw: str | Mapping | StageOutput) -> StageOutput:
        if isinstance(raw, cls):
            return raw
        data = json.loads(raw) if isinstance(raw, str) else raw
        if not isinstance(data, Mapping) or set(data) != {"content", "uncertainties"}:
            raise ValueError("Stage output requires content and uncertainties")
        return cls(data["content"], data["uncertainties"])


@dataclass(frozen=True)
class StageRecord:
    round: int
    stage: str
    output: StageOutput


@dataclass(frozen=True)
class StageRequest:
    round: int
    stage: str
    system_prompt: str
    task: str
    inputs: tuple[Evidence, ...]
    context: tuple[StageRecord, ...]

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class CognitiveResult:
    output: str
    observations: str
    critique: str
    uncertainties: tuple[str, ...]
    trace: tuple[StageRecord, ...]

    def to_dict(self) -> dict:
        return asdict(self)


Backend = Callable[[StageRequest], str | Mapping | StageOutput]


class Cognition:
    """Run one to three four-stage rounds, or request individual stages.

    A backend is a callable. Alternatively, pass a mapping from each stage
    name to a callable to use independently configured agents.
    """

    def __init__(
        self, backend: Backend | Mapping[str, Backend] | None = None,
        *, rounds: int = 1, prompts: Mapping[str, str] | None = None,
    ) -> None:
        if type(rounds) is not int or not 1 <= rounds <= 3:
            raise ValueError("rounds must be an integer from 1 to 3")
        if isinstance(backend, Mapping):
            if set(backend) != set(STAGES) or not all(map(callable, backend.values())):
                raise ValueError("Provide a callable backend for each of the four stages")
            backend = dict(backend)
        elif backend is not None and not callable(backend):
            raise TypeError("backend must be callable")
        overrides = dict(prompts or {})
        if set(overrides) - set(STAGES) or any(
            not isinstance(value, str) or not value.strip() for value in overrides.values()
        ):
            raise ValueError("Prompt overrides require valid stage names and non-empty text")
        self.backend = backend
        self.rounds = rounds
        self.prompts = {**PROMPTS, **overrides}

    @staticmethod
    def _validate_inputs(inputs: Sequence[Evidence], task: str) -> tuple[Evidence, ...]:
        items = tuple(inputs)
        if not items or not all(isinstance(item, Evidence) for item in items):
            raise ValueError("Provide at least one Evidence item")
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Provide a non-empty task")
        return items

    def _history(self, history: Sequence[StageRecord | Mapping]) -> tuple[StageRecord, ...]:
        if len(history) > self.rounds * len(STAGES):
            raise ValueError("History exceeds configured rounds")
        records = []
        for i, record in enumerate(history):
            if not isinstance(record, StageRecord):
                if not isinstance(record, Mapping) or set(record) != {"round", "stage", "output"}:
                    raise ValueError("Invalid history record")
                record = StageRecord(record["round"], record["stage"],
                                     StageOutput.parse(record["output"]))
            if (type(record.round) is not int or record.round != i // 4 + 1
                    or record.stage != STAGES[i % 4]
                    or not isinstance(record.output, StageOutput)):
                raise ValueError("History must follow the configured stage order")
            records.append(record)
        return tuple(records)

    def next_step(
        self, *, inputs: Sequence[Evidence], task: str,
        history: Sequence[StageRecord | Mapping] = (),
    ) -> StageRequest | CognitiveResult:
        """Return the next request or completed result. No model calls occur."""
        items = self._validate_inputs(inputs, task)
        records = self._history(history)
        i = len(records)
        if i == 4 * self.rounds:
            perception, _, critique, refinement = records[-4:]
            return CognitiveResult(
                refinement.output.content, perception.output.content,
                critique.output.content, refinement.output.uncertainties, records,
            )
        stage = STAGES[i % 4]
        # Include the current round and, on later rounds, the previous refinement.
        start = i - i % 4
        context = records[max(0, start - 1):]
        return StageRequest(i // 4 + 1, stage, COMMON + "\n\n" + self.prompts[stage],
                            task, items, context)

    def process(self, *, inputs: Sequence[Evidence], task: str) -> CognitiveResult:
        """Execute all stages synchronously using the configured backend(s)."""
        if self.backend is None:
            raise ValueError("Configure a backend or use next_step for native agents")
        history: list[StageRecord] = []
        while True:
            step = self.next_step(inputs=inputs, task=task, history=history)
            if isinstance(step, CognitiveResult):
                return step
            backend = self.backend[step.stage] if isinstance(self.backend, Mapping) else self.backend
            output = StageOutput.parse(backend(step))
            history.append(StageRecord(step.round, step.stage, output))
