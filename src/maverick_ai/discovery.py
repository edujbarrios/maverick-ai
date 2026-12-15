# SPDX-License-Identifier: MPL-2.0
"""Offline machine-readable discovery and structural response contracts."""
from __future__ import annotations

import json
from importlib.resources import files

from .core import MAX_INPUTS, MAX_OUTPUT_CHARS
from .prompts import STAGES

SCHEMA_NAMES = ("stage-output", "stage-record")


def capabilities() -> dict:
    """Return the manifest shipped with the installed package."""
    return json.loads(files("maverick_ai").joinpath("resources").joinpath(
        "capabilities.json").read_text(encoding="utf-8"))


def schema(name: str) -> dict:
    """Return a JSON Schema (Draft 2020-12) for a native stage response.

    The engine also checks semantic constraints (current stage, evidence IDs,
    aggregate length), which cannot be expressed by this static schema alone.
    """
    strings = {"type": "array", "maxItems": 100,
               "items": {"type": "string", "minLength": 1,
                         "maxLength": 2000, "pattern": r"\S"}}
    output = {
        "type": "object",
        "additionalProperties": False,
        "required": ["content", "uncertainties"],
        "properties": {
            "content": {"type": "string", "minLength": 1,
                        "maxLength": MAX_OUTPUT_CHARS, "pattern": r"\S"},
            **{field: strings.copy() for field in (
                "uncertainties", "observations", "inferences",
                "contradictions", "unsupported_claims")},
            "evidence_refs": {"type": "array", "maxItems": MAX_INPUTS,
                              "items": {"type": "integer", "minimum": 1,
                                        "maximum": MAX_INPUTS}},
        },
    }
    if name == "stage-output":
        body = output
    elif name == "stage-record":
        body = {
            "type": "object",
            "additionalProperties": False,
            "required": ["round", "stage", "output"],
            "properties": {
                "round": {"type": "integer", "minimum": 1, "maximum": 3},
                "stage": {"type": "string", "enum": list(STAGES)},
                "output": output,
            },
        }
    else:
        raise ValueError("Unknown schema name")
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": f"MAVERICK AI {name}", **body}
