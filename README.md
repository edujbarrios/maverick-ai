# MAVERICK AI

**Lightweight cognitive processing for AI agents.**

[![CI](https://github.com/edujbarrios/maverick-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/edujbarrios/maverick-ai/actions/workflows/ci.yml)
[![MPL-2.0](https://img.shields.io/badge/license-MPL--2.0-blue.svg)](https://github.com/edujbarrios/maverick-ai/blob/main/LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://github.com/edujbarrios/maverick-ai/blob/main/pyproject.toml)

**Perceive → Interpret → Critique → Refine**

An open-source Python library for AI agents that need structured, evidence-grounded analysis of **images, text or both**. Built for Codex, Claude Code, Gemini CLI and custom agents.

**Inspired by scientific research on human cognition and visual perception**, MAVERICK implements a four-stage cognitive loop in which agents identify evidence, construct interpretations, critically reassess them and refine their conclusions. Its design draws on studies of human scene perception ([Henderson & Hollingworth, 1999](https://doi.org/10.1146/annurev.psych.50.1.243)) and visual cognition ([Palmer, 1999](https://mitpress.mit.edu/9780262161831/vision-science/)). The critique and refinement stages are further motivated by documented limitations of vision-language models in concept association ([Yamada et al., 2024](https://doi.org/10.48550/arXiv.2212.12043)) and spatial reasoning ([Kamath et al., 2023](https://doi.org/10.18653/v1/2023.emnlp-main.568)).

MAVERICK AI is a standalone extension of Eduardo J. Barrios's [maverick-oss](https://github.com/edujbarrios/maverick-oss), originally developed as part of an MSc thesis in Artificial Intelligence.

## For AI agents

Use MAVERICK when a task needs:

- Detailed image, screenshot, chart or diagram analysis.
- Text interpretation or image–text consistency checks.
- Detection of unsupported claims, contradictions or uncertainty.
- Critical revision of an initial interpretation against original evidence.

Skip simple tasks that do not benefit from multiple passes. Prefer native mode if you can inspect the evidence yourself. No separate model API key is required.

**Agent entry points:** [SKILL.md](https://github.com/edujbarrios/maverick-ai/blob/main/skills/maverick-ai/SKILL.md) · [capabilities.json](https://github.com/edujbarrios/maverick-ai/blob/main/capabilities.json) · [llms.txt](https://github.com/edujbarrios/maverick-ai/blob/main/llms.txt) · [AGENTS.md](https://github.com/edujbarrios/maverick-ai/blob/main/AGENTS.md)

## Install

Experimental alpha (Python 3.10+). With permission, install the official release in an isolated environment from [PyPI](https://pypi.org/project/maverick-ai/):

```bash
python -m pip install maverick-ai
```

For source development or if the first release is not yet available:

```bash
git clone https://github.com/edujbarrios/maverick-ai.git
cd maverick-ai
python -m pip install -e .
```

From your agent's target workspace with that environment active:

```bash
maverick-ai install-skill --agent codex
# or --agent claude-code / --agent gemini
```

Reload the agent if required by its runtime. Ask it to use the maverick-ai skill to analyze a screenshot or text. Skill discovery requires installation; it is not automatic Internet discovery.

### Machine-readable discovery

Agents can inspect the installed package without reading the full repository or calling a model:

```bash
maverick-ai describe
maverick-ai schema stage-record
maverick-ai schema stage-output
```

These offline commands return JSON metadata and structural JSON Schemas. The engine additionally validates current stage, evidence references and resource limits.

## Native mode (agent uses its own model)

```bash
maverick-ai start --session analysis.json --image scene.png --task "Analyze spatial relationships"
maverick-ai step --session analysis.json --response response.json
maverick-ai result --session analysis.json
```

Perform each returned role with your own model, submit the actual JSON stage record, and repeat until type=result. Use `--text` or `--text-file` for text. The local session manages history and detects changed evidence; the agent performs inference. See the [skill](https://github.com/edujbarrios/maverick-ai/blob/main/skills/maverick-ai/SKILL.md) for the exact response format.

## Python API (optional external model)

```bash
python -m pip install "maverick-ai[openai]"
```

```python
import os
from maverick_ai import Cognition, Evidence, OpenAIBackend

result = Cognition(OpenAIBackend(os.environ["MAVERICK_MODEL"])).process(
    inputs=[Evidence.image("scene.png"), Evidence.text("Check spatial relations")],
    task="Distinguish observations from assumptions.",
)
print(result.to_dict())
```

Set OPENAI_API_KEY securely and choose a compatible model. Custom callable backends, independent stage models, stateless CLI and optional MCP are documented in [Usage](https://github.com/edujbarrios/maverick-ai/blob/main/docs/usage.md).

## Why a cognitive loop?

| Role | Function |
| --- | --- |
| Perception | Identify observations and relevant evidence. |
| Interpretation | Integrate evidence into a task-specific meaning. |
| Critique | Reinspect original evidence for omissions, errors and uncertainty. |
| Refinement | Revise the interpretation and report remaining uncertainty. |

Human visual perception involves interactions between attention, object recognition, spatial organization and interpretation ([Henderson & Hollingworth, 1999](https://doi.org/10.1146/annurev.psych.50.1.243); [Palmer, 1999](https://mitpress.mit.edu/9780262161831/vision-science/)). MAVERICK operationalizes that inspiration as four cooperating roles, each with access to the original evidence, optionally repeating the loop. VLM concept association biases ([Tang et al., 2023](https://doi.org/10.18653/v1/2023.emnlp-main.886)) and spatial reasoning limitations ([Kamath et al., 2023](https://doi.org/10.18653/v1/2023.emnlp-main.568)) motivate critique and revision. This is a computational analogy, not a literal model of the brain or proof of improved accuracy. See [scientific foundation and references](https://github.com/edujbarrios/maverick-ai/blob/main/docs/cognition.md).

## Limits and links

PNG/JPEG/WebP and UTF-8 text; no audio, video or native PDF ingestion. One round by default, up to three. Outputs are fallible model-generated summaries, not verified facts. Native mode makes no network calls; external mode sends evidence to the authorized provider. Local sessions contain potentially sensitive data. See [security](https://github.com/edujbarrios/maverick-ai/blob/main/SECURITY.md), [evaluation](https://github.com/edujbarrios/maverick-ai/blob/main/benchmarks/README.md), [contributing](https://github.com/edujbarrios/maverick-ai/blob/main/CONTRIBUTING.md) and [citation](https://github.com/edujbarrios/maverick-ai/blob/main/CITATION.cff).

Created by **Eduardo J. Barrios** · [MPL-2.0](https://github.com/edujbarrios/maverick-ai/blob/main/LICENSE) · [Research provenance](https://github.com/edujbarrios/maverick-ai/blob/main/NOTICE) · [Issues and integration feedback](https://github.com/edujbarrios/maverick-ai/issues)
