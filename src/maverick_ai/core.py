# SPDX-License-Identifier: MPL-2.0
"""Provider-independent cognitive loop with an explicit, serializable trace."""
from __future__ import annotations

import hashlib
import json
from io import BytesIO
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from .prompts import COMMON, PROMPTS, STAGES

IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg",
               ".jpeg": "image/jpeg", ".webp": "image/webp"}
MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_TEXT_CHARS = 100_000
MAX_IMAGE_PIXELS = 25_000_000
MAX_INPUTS = 12
MAX_TOTAL_IMAGE_BYTES = 40 * 1024 * 1024
MAX_OUTPUT_CHARS = 30_000
MAX_TASK_CHARS = 10_000
MAX_STAGE_JSON_CHARS = 1_000_000


def strict_json_loads(raw: str | bytes) -> Any:
    """Reject ambiguous JSON rather than silently accepting duplicate keys."""
    def object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result

    def reject_constant(value: str) -> Any:
        raise ValueError("Non-finite JSON constant")

    try:
        return json.loads(raw, object_pairs_hook=object_pairs, parse_constant=reject_constant)
    except RecursionError as exc:
        raise ValueError("JSON nesting exceeds supported limits") from exc


def validate_unicode(value: str) -> None:
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("Text contains invalid Unicode") from exc


def read_image(path: Path) -> bytes:
    from PIL import Image, UnidentifiedImageError

    if path.suffix.lower() not in IMAGE_TYPES or not path.is_file():
        raise ValueError("Image must be a local PNG, JPEG or WebP file")
    with path.open('rb') as stream:
        data = stream.read(MAX_IMAGE_BYTES + 1)
    if not 0 < len(data) <= MAX_IMAGE_BYTES:
        raise ValueError('Image size outside supported limits')
    expected = {'image/png': 'PNG', 'image/jpeg': 'JPEG', 'image/webp': 'WEBP'}
    try:
        with Image.open(BytesIO(data)) as image:
            if image.format != expected[IMAGE_TYPES[path.suffix.lower()]]:
                raise ValueError('Image format does not match extension')
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise ValueError('Image exceeds pixel limit')
            if getattr(image, 'n_frames', 1) != 1:
                raise ValueError('Animated images are not supported')
            image.verify()
        with Image.open(BytesIO(data)) as image:
            image.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError('Invalid or unsafe image file') from exc
    return data


@dataclass(frozen=True)
class Evidence:
    """Text or a local image path. No network fetching is performed."""

    kind: str
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip():
            raise ValueError("Evidence must contain a non-empty string")
        validate_unicode(self.value)
        if self.kind == "image":
            path = Path(self.value).expanduser().resolve()
            if path.suffix.lower() not in IMAGE_TYPES or not path.is_file():
                raise ValueError("Image must be a local PNG, JPEG or WebP file")
            if not 0 < path.stat().st_size <= MAX_IMAGE_BYTES:
                raise ValueError("Image must be non-empty and at most 20 MiB")
            read_image(path)
            object.__setattr__(self, "value", str(path))
        elif self.kind != "text":
            raise ValueError("Supported evidence kinds: text, image")
        elif len(self.value) > MAX_TEXT_CHARS:
            raise ValueError("Text exceeds 100,000 characters")

    def fingerprint(self) -> str:
        data = read_image(Path(self.value)) if self.kind == "image" else self.value.encode("utf-8")
        return hashlib.sha256(self.kind.encode() + b"\x00" + data).hexdigest()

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
    observations: tuple[str, ...] = ()
    inferences: tuple[str, ...] = ()
    evidence_refs: tuple[int, ...] = ()
    contradictions: tuple[str, ...] = ()
    unsupported_claims: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.content, str) or not self.content.strip():
            raise ValueError("Stage content must be non-empty text")
        validate_unicode(self.content)
        if len(self.content) > MAX_OUTPUT_CHARS:
            raise ValueError("Stage content exceeds limit")
        for field in ("uncertainties", "observations", "inferences", "contradictions", "unsupported_claims"):
            values = getattr(self, field)
            if not isinstance(values, (tuple, list)) or len(values) > 100 or not all(
                isinstance(item, str) and item.strip() and len(item) <= 2000 for item in values
            ):
                raise ValueError(f"{field} must contain at most 100 non-empty strings")
            for item in values:
                validate_unicode(item)
            object.__setattr__(self, field, tuple(values))
        if not isinstance(self.evidence_refs, (tuple, list)) or not all(
            type(item) is int and 1 <= item <= MAX_INPUTS for item in self.evidence_refs
        ) or len(self.evidence_refs) > MAX_INPUTS:
            raise ValueError("Evidence references must be positive input IDs")
        object.__setattr__(self, "evidence_refs", tuple(self.evidence_refs))
        if sum(len(s) for field in ("uncertainties", "observations", "inferences", "contradictions", "unsupported_claims")
               for s in getattr(self, field)) > MAX_OUTPUT_CHARS:
            raise ValueError("Structured stage output exceeds limit")


    @classmethod
    def parse(cls, raw: str | Mapping | StageOutput) -> StageOutput:
        if isinstance(raw, cls):
            return raw
        if isinstance(raw, str) and len(raw) > MAX_STAGE_JSON_CHARS:
            raise ValueError("Stage JSON exceeds size limit")
        data = strict_json_loads(raw) if isinstance(raw, str) else raw
        required = {"content", "uncertainties"}
        optional = {"observations", "inferences", "evidence_refs", "contradictions", "unsupported_claims"}
        if not isinstance(data, Mapping) or not required <= set(data) or set(data) - required - optional:
            raise ValueError("Stage output requires content and uncertainties; unknown fields are rejected")
        return cls(**data)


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
    structured: StageOutput | None = None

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
        validate_unicode(task)
        if len(items) > MAX_INPUTS or len(task) > MAX_TASK_CHARS:
            raise ValueError("Too many inputs or task exceeds 10,000 characters")
        if sum(len(item.value) for item in items if item.kind == "text") > MAX_TEXT_CHARS:
            raise ValueError("Combined text exceeds 100,000 characters")
        if sum(Path(item.value).stat().st_size for item in items if item.kind == "image") > MAX_TOTAL_IMAGE_BYTES:
            raise ValueError("Combined image size exceeds 40 MiB")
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
        if any(ref > len(items) for record in records for ref in record.output.evidence_refs):
            raise ValueError("Evidence reference is outside the input list")
        i = len(records)
        if i == 4 * self.rounds:
            perception, _, critique, refinement = records[-4:]
            return CognitiveResult(
                refinement.output.content, perception.output.content,
                critique.output.content, refinement.output.uncertainties, records, refinement.output,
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
        items = self._validate_inputs(inputs, task)
        fingerprints = tuple(item.fingerprint() for item in items)
        history: list[StageRecord] = []
        while True:
            if tuple(item.fingerprint() for item in items) != fingerprints:
                raise ValueError("Original evidence changed during analysis")
            step = self.next_step(inputs=items, task=task, history=history)
            if isinstance(step, CognitiveResult):
                return step
            backend = self.backend[step.stage] if isinstance(self.backend, Mapping) else self.backend
            assert backend is not None
            output = StageOutput.parse(backend(step))
            history.append(StageRecord(step.round, step.stage, output))
