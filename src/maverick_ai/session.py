# SPDX-License-Identifier: MPL-2.0
"""Explicit local session files. No background processes or remote storage."""
from __future__ import annotations

import json
import os
import tempfile
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterator

from .core import Cognition, CognitiveResult, Evidence, StageOutput, MAX_INPUTS, strict_json_loads

MAX_JSON_BYTES = 8 * 1024 * 1024


def load_json(path: Path) -> Any:
    if not path.is_file():
        raise ValueError("JSON input must be a regular file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_JSON_BYTES + 1)
    if len(raw) > MAX_JSON_BYTES:
        raise ValueError("JSON file exceeds 8 MiB")
    return strict_json_loads(raw)


def _encode(state: dict) -> bytes:
    raw = json.dumps(state, ensure_ascii=False).encode("utf-8")
    if len(raw) > MAX_JSON_BYTES:
        raise ValueError("Session exceeds 8 MiB")
    return raw


def _check_path(path: Path) -> None:
    if path.is_symlink():
        raise ValueError("Refusing a symlinked session file")


def write_new(path: Path, state: dict) -> None:
    raw = _encode(state)
    _check_path(path)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def _replace(path: Path, state: dict) -> None:
    raw = _encode(state)
    _check_path(path)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".maverick-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


@contextmanager
def _writer_lock(path: Path) -> Iterator[None]:
    # An exclusive sidecar lock prevents cooperating CLI writers from
    # overwriting one another. A crash may leave a lock; see the usage guide.
    lock = path.with_name("." + path.name + ".lock")
    fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.close(fd)
        yield
    finally:
        lock.unlink(missing_ok=True)


def _request(state: dict):
    required = {"schema_version", "task", "rounds", "inputs", "fingerprints", "history"}
    if (not isinstance(state, dict) or set(state) != required
            or type(state.get("schema_version")) is not int
            or state["schema_version"] != 1
            or not isinstance(state["inputs"], list)
            or not 1 <= len(state["inputs"]) <= MAX_INPUTS
            or not isinstance(state["history"], list)):
        raise ValueError("Invalid session schema")
    if not all(isinstance(item, dict) and set(item) == {"kind", "value"} for item in state["inputs"]):
        raise ValueError("Invalid session evidence")
    inputs = [Evidence(**item) for item in state["inputs"]]
    if [item.fingerprint() for item in inputs] != state["fingerprints"]:
        raise ValueError("Original evidence changed; start a new session")
    return Cognition(rounds=state["rounds"]).next_step(
        inputs=inputs, task=state["task"], history=state["history"])


def start(path: Path, *, inputs: list[Evidence], task: str, rounds: int = 1):
    request = Cognition(rounds=rounds).next_step(inputs=inputs, task=task)
    state: dict[str, Any] = {"schema_version": 1, "task": task, "rounds": rounds,
             "inputs": [asdict(item) for item in inputs],
             "fingerprints": [item.fingerprint() for item in inputs], "history": []}
    with _writer_lock(path):
        write_new(path, state)
    return request


def current(path: Path):
    _check_path(path)
    return _request(load_json(path))


def advance(path: Path, response: dict):
    with _writer_lock(path):
        _check_path(path)
        state = load_json(path)
        step = _request(state)
        if isinstance(step, CognitiveResult):
            raise ValueError("Session already complete")
        if not isinstance(response, dict) or set(response) != {"round", "stage", "output"}:
            raise ValueError("Response must contain round, stage and output")
        if type(response["round"]) is not int or response["round"] != step.round or response["stage"] != step.stage:
            raise ValueError("Response does not match current round and stage")
        output = StageOutput.parse(response["output"])
        state["history"].append({"round": step.round, "stage": step.stage, "output": asdict(output)})
        result = _request(state)
        _replace(path, state)
        return result
