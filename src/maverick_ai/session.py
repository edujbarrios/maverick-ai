# SPDX-License-Identifier: MPL-2.0
"""Explicit local session files. No background processes or remote storage."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from .core import Cognition, CognitiveResult, Evidence, StageOutput

MAX_JSON_BYTES = 8 * 1024 * 1024


def load_json(path: Path) -> Any:
    with path.open("rb") as stream:
        raw = stream.read(MAX_JSON_BYTES + 1)
    if len(raw) > MAX_JSON_BYTES:
        raise ValueError("JSON file exceeds 8 MiB")
    return json.loads(raw)


def write_new(path: Path, state: dict) -> None:
    # Explicit, exclusive creation; mode 0600 on POSIX.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        json.dump(state, stream, ensure_ascii=False)


def _replace(path: Path, state: dict) -> None:
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".maverick-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(state, stream, ensure_ascii=False)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def _request(state: dict):
    if not isinstance(state, dict) or state.get("schema_version") != 1:
        raise ValueError("Invalid session schema")
    inputs = [Evidence(**item) for item in state["inputs"]]
    if [item.fingerprint() for item in inputs] != state["fingerprints"]:
        raise ValueError("Original evidence changed; start a new session")
    return Cognition(rounds=state["rounds"]).next_step(
        inputs=inputs, task=state["task"], history=state["history"])


def start(path: Path, *, inputs: list[Evidence], task: str, rounds: int = 1):
    from dataclasses import asdict

    request = Cognition(rounds=rounds).next_step(inputs=inputs, task=task)
    state: dict[str, Any] = {"schema_version": 1, "task": task, "rounds": rounds,
             "inputs": [asdict(item) for item in inputs],
             "fingerprints": [item.fingerprint() for item in inputs], "history": []}
    write_new(path, state)
    return request


def current(path: Path):
    return _request(load_json(path))


def advance(path: Path, response: dict):
    state = load_json(path)
    step = _request(state)
    if isinstance(step, CognitiveResult):
        raise ValueError("Session already complete")
    if not isinstance(response, dict) or set(response) != {"round", "stage", "output"}:
        raise ValueError("Response must contain round, stage and output")
    if type(response["round"]) is not int or response["round"] != step.round or response["stage"] != step.stage:
        raise ValueError("Response does not match current round and stage")
    output = StageOutput.parse(response["output"])
    from dataclasses import asdict
    state["history"].append({"round": step.round, "stage": step.stage, "output": asdict(output)})
    result = _request(state)
    _replace(path, state)
    return result
