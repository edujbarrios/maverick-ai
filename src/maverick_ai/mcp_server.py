# SPDX-License-Identifier: MPL-2.0
"""Optional local stdio MCP server; native, stateless, no model API calls."""
from __future__ import annotations

from .core import Cognition, CognitiveResult, Evidence, MAX_INPUTS


def next_stage(task: str, inputs: list[dict], history: list[dict] | None = None,
               rounds: int = 1) -> dict:
    """Get the next cognitive role for authorized local image/text evidence."""
    if not 1 <= len(inputs) <= MAX_INPUTS:
        raise ValueError("Unsupported number of evidence items")
    if not all(isinstance(item, dict) and set(item) == {"kind", "value"} for item in inputs):
        raise ValueError("Invalid evidence item")
    if history is not None and not isinstance(history, list):
        raise ValueError("History must be a list")
    items = [Evidence(**item) for item in inputs]
    value = Cognition(rounds=rounds).next_step(inputs=items, task=task, history=[] if history is None else history)
    return {"type": "result" if isinstance(value, CognitiveResult) else "stage", **value.to_dict()}


def main() -> None:
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise SystemExit('Install with pip install "maverick-ai[mcp]"') from exc
    server = FastMCP("maverick-ai")
    server.tool(name="maverick_next")(next_stage)
    server.run(transport="stdio")
