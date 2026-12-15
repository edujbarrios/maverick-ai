# SPDX-License-Identifier: MPL-2.0
"""JSON command line for terminal-capable AI agents."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__
from .core import Cognition, CognitiveResult, Evidence, MAX_TEXT_CHARS, MAX_INPUTS, strict_json_loads
from .providers import OpenAIBackend
from .discovery import SCHEMA_NAMES, capabilities, schema
from .session import MAX_JSON_BYTES, advance, current, load_json, start
from .skills import DESTINATIONS, install_skill


def _inputs(args):
    if len(args.text) + len(args.text_file) + len(args.image) > MAX_INPUTS:
        raise ValueError("Too many inputs")
    inputs = [Evidence.text(t) for t in args.text]
    for path in args.text_file:
        if not path.is_file():
            raise ValueError("Text input must be a regular file")
        with path.open("r", encoding="utf-8-sig") as stream:
            inputs.append(Evidence.text(stream.read(MAX_TEXT_CHARS + 1)))
    inputs += [Evidence.image(p) for p in args.image]
    return inputs


def _read_json(value):
    if value == "-":
        raw = sys.stdin.read(MAX_JSON_BYTES + 1)
        if len(raw.encode("utf-8")) > MAX_JSON_BYTES:
            raise ValueError("JSON exceeds 8 MiB")
        return strict_json_loads(raw)
    return load_json(Path(value))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="maverick-ai")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("describe", help="Print installed capability manifest as JSON (offline)")
    contract = sub.add_parser("schema", help="Print JSON Schema for stage responses")
    contract.add_argument("name", choices=SCHEMA_NAMES, nargs="?", default="stage-record")
    for name in ("next", "analyze", "start"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--task", required=True)
        cmd.add_argument("--text", action="append", default=[])
        cmd.add_argument("--text-file", action="append", default=[], type=Path)
        cmd.add_argument("--image", action="append", default=[], type=Path)
        cmd.add_argument("--rounds", type=int, default=1)
        if name == "next":
            cmd.add_argument("--history", help="JSON array of completed stages; - for stdin")
        elif name == "start":
            cmd.add_argument("--session", required=True, type=Path)
        else:
            cmd.add_argument("--model", default=os.environ.get("MAVERICK_MODEL"))
            cmd.add_argument("--base-url", default=None)
            cmd.add_argument("--no-json-mode", action="store_true")
            cmd.add_argument("--max-tokens", type=int, default=1500)
            cmd.add_argument("--timeout", type=float, default=60)
    for name in ("step", "result"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--session", required=True, type=Path)
        if name == "step":
            cmd.add_argument("--response", required=True, help="Stage record JSON path or - for stdin")
    skill = sub.add_parser("install-skill")
    skill.add_argument("--agent", choices=DESTINATIONS, required=True)
    skill.add_argument("--workspace", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    try:
        if args.command in ("describe", "schema"):
            print(json.dumps(capabilities() if args.command == "describe" else schema(args.name), ensure_ascii=True))
            return 0
        if args.command == "install-skill":
            path = install_skill(args.agent, args.workspace)
            print(json.dumps({"type": "skill-installed", "path": str(path)}))
            return 0
        if args.command == "step":
            value = advance(args.session, _read_json(args.response))
        elif args.command == "result":
            value = current(args.session)
        elif args.command == "start":
            value = start(args.session, inputs=_inputs(args), task=args.task, rounds=args.rounds)
        elif args.command == "next":
            history = _read_json(args.history) if args.history else []
            if not isinstance(history, list):
                raise ValueError("History must be a JSON array")
            value = Cognition(rounds=args.rounds).next_step(
                inputs=_inputs(args), task=args.task, history=history)
        else:
            if not args.model:
                raise ValueError("Set --model or MAVERICK_MODEL")
            backend = OpenAIBackend(args.model, base_url=args.base_url,
                                    json_mode=not args.no_json_mode,
                                    max_tokens=args.max_tokens, timeout=args.timeout)
            value = Cognition(backend, rounds=args.rounds).process(inputs=_inputs(args), task=args.task)
        kind = "result" if isinstance(value, CognitiveResult) else "stage"
        print(json.dumps({"type": kind, **value.to_dict()}, ensure_ascii=True))
        return 0
    except Exception as exc:
        # Never echo provider payloads, keys or untrusted data into diagnostics.
        print(f"maverick-ai: {type(exc).__name__}; check arguments, session, evidence or provider configuration", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
