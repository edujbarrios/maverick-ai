# SPDX-License-Identifier: MPL-2.0
"""Machine-readable command line for terminal-capable AI agents."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__
from .core import Cognition, CognitiveResult, Evidence
from .providers import OpenAIBackend


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="maverick-ai")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("next", "analyze"):
        cmd = sub.add_parser(name, help="Native stage handoff" if name == "next" else "Run with an external model")
        cmd.add_argument("--task", required=True)
        cmd.add_argument("--text", action="append", default=[])
        cmd.add_argument("--text-file", action="append", default=[], type=Path)
        cmd.add_argument("--image", action="append", default=[], type=Path)
        cmd.add_argument("--rounds", type=int, default=1)
        if name == "next":
            cmd.add_argument("--history", help="JSON array of completed stages; - for stdin")
        else:
            cmd.add_argument("--model", default=os.environ.get("MAVERICK_MODEL"))
            cmd.add_argument("--base-url", default=None)
            cmd.add_argument("--no-json-mode", action="store_true")
    args = parser.parse_args(argv)
    try:
        inputs = [Evidence.text(t) for t in args.text]
        inputs += [Evidence.text(p.read_text(encoding="utf-8")) for p in args.text_file]
        inputs += [Evidence.image(p) for p in args.image]
        if args.command == "next":
            history = []
            if args.history:
                history = json.loads(sys.stdin.read() if args.history == "-" else
                                     Path(args.history).read_text(encoding="utf-8"))
                if not isinstance(history, list):
                    raise ValueError("History must be a JSON array")
            value = Cognition(rounds=args.rounds).next_step(
                inputs=inputs, task=args.task, history=history)
            kind = "result" if isinstance(value, CognitiveResult) else "stage"
        else:
            if not args.model:
                raise ValueError("Set --model or MAVERICK_MODEL")
            backend = OpenAIBackend(args.model, base_url=args.base_url,
                                    json_mode=not args.no_json_mode)
            value = Cognition(backend, rounds=args.rounds).process(inputs=inputs, task=args.task)
            kind = "result"
        print(json.dumps({"type": kind, **value.to_dict()}, ensure_ascii=False))
        return 0
    except Exception as exc:
        # Keep stdout machine-readable and avoid echoing credentials or provider payloads.
        print(f"maverick-ai: {type(exc).__name__}", file=sys.stderr)
        if isinstance(exc, (ValueError, RuntimeError)) and exc.__class__ in (ValueError, RuntimeError):
            print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
