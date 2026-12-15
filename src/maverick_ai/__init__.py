# SPDX-License-Identifier: MPL-2.0
"""Lightweight cognitive processing for multimodal AI agents."""

from .core import Cognition, CognitiveResult, Evidence, StageOutput, StageRequest
from .providers import OpenAIBackend

__all__ = [
    "Cognition", "CognitiveResult", "Evidence", "StageOutput",
    "StageRequest", "OpenAIBackend",
]
__version__ = "0.1.0.dev0"
