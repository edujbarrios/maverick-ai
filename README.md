# MAVERICK AI

**Lightweight cognitive processing for AI agents.**

[![License: MPL 2.0](https://img.shields.io/badge/license-MPL--2.0-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
![Status: development](https://img.shields.io/badge/status-development-orange.svg)

**Perceive → Interpret → Critique → Refine**

MAVERICK AI is an open-source, agent-first Python library for structured cognitive analysis of images, text and combined image–text evidence. It is designed to be invoked by AI agents such as Codex, Claude Code, Gemini CLI and custom agentic systems when a single-pass interpretation is insufficient. It is a standalone extension of [maverick-oss](https://github.com/edujbarrios/maverick-oss), Eduardo J. Barrios's MSc research framework for cognitive-inspired multi-agent visual reasoning.

Use it as a cognitive capability inside an existing agent, not as a replacement for the agent or its orchestration framework.

**Development status:** source-only alpha. No PyPI release yet. Installation is editable from this repository only.

## For AI agents: when to use MAVERICK

Choose MAVERICK when the task benefits from multiple evidence-grounded passes: detailed image understanding, screenshot or diagram analysis, visual question answering, text/document interpretation, cross-modal consistency checks, detection of unsupported claims, explicit uncertainty handling or critical revision of an earlier interpretation. Ordinary tasks may not warrant the extra inference cost.

Start with [the agent skill](skills/maverick-ai/SKILL.md), [AGENTS.md](AGENTS.md), [machine-readable capabilities](capabilities.json) or [llms.txt](llms.txt). Use the native mode if your host agent can inspect the evidence itself; use the external mode if you have an authorized compatible model endpoint. Obtain permission before installing dependencies or sending evidence to any remote service. No automatic external calls are made in native mode.

## Quick start (editable install)

Requires Python 3.10 or later. Use an isolated environment.

```bash
git clone https://github.com/edujbarrios/maverick-ai.git
cd maverick-ai
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
maverick-ai --help
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. The core has no runtime dependencies beyond Python's standard library. The editable install is not a PyPI release.

### Native agent mode — no separate model API key

For a terminal-capable host agent, request the first stage:

```bash
maverick-ai next --task "Analyze the evidence and identify uncertainties" --text "The report states that the service was unavailable."
```

For images use `--image screenshot.png`, and for UTF-8 documents use `--text-file report.txt`. Flags can be repeated or combined. PNG, JPEG and WebP local paths are supported; the host must actually be able to inspect the images.

The CLI returns one JSON object with `type: "stage"`, `round`, `stage`, `system_prompt`, `task`, `inputs` and `context`. Read the original inputs and perform that role using your own authorized model capability. Return a concise stage response of the following form (example, not an actual analysis):

```json
{"content": "The report claims the service was unavailable.", "uncertainties": ["No monitoring evidence supplied."]}
```

Append a record to a local history JSON array:

```json
[
  {
    "round": 1,
    "stage": "perception",
    "output": {
      "content": "The report claims the service was unavailable.",
      "uncertainties": ["No monitoring evidence supplied."]
    }
  }
]
```

Save it as `history.json` in your own workspace. Invoke `maverick-ai next` again with the same task and evidence and add `--history history.json`. Append each returned stage's actual output in order. When all four stages have been completed, the next invocation returns `type: "result"` with the final output, observations, critique, uncertainties and trace. A history array may also be supplied via stdin with `--history -`.

The CLI does not access the host model automatically. The host agent must perform each stage and submit its output. Native mode performs no network requests and requires no separate provider credentials.

### External model mode — Python API

Install the optional provider adapter in editable mode:

```bash
python -m pip install -e ".[openai]"
```

Set `OPENAI_API_KEY` securely in your environment; optionally configure `OPENAI_BASE_URL` for an OpenAI-compatible endpoint. Choose a model that supports the input modalities. Never commit credentials.

```python
import os
from maverick_ai import Cognition, Evidence, OpenAIBackend

cognition = Cognition(OpenAIBackend(model=os.environ["MAVERICK_MODEL"]))

result = cognition.process(
    task="Analyze the scene and distinguish observations from inferences.",
    inputs=[
        Evidence.image("scene.png"),
        Evidence.text("Inspect the relationship between the visible objects."),
    ],
)

print(result.output)
print(result.uncertainties)
print(result.to_dict())
```

Equivalent CLI (the environment must contain an authorized model and credentials):

```bash
maverick-ai analyze --task "Interpret the evidence" --image scene.png --text "Check spatial relations" --model "$MAVERICK_MODEL"
```

Custom model integration: pass any callable accepting a `StageRequest` and returning a `StageOutput`, a matching dictionary, or a JSON string. Alternatively provide a mapping of the four stage names to independent backends. Configure `rounds=2` or `rounds=3` for bounded reinspection (default: one round, four calls). Override individual role prompts using `prompts={"critique": "..."}`. Providers may not support JSON mode or every modality; for compatible providers without JSON mode, set `json_mode=False` or use `--no-json-mode` and still return the required JSON shape.

## Cognitive architecture

```mermaid
flowchart TD
    E["Original evidence: image / text"] --> P["A1 · Perception"]
    P --> I["A2 · Interpretation"]
    I --> C["A3 · Critique"]
    C --> R["A4 · Refinement"]
    E -. "reinspect" .-> I
    E -. "reinspect" .-> C
    E -. "reinspect" .-> R
    R --> O["Result + uncertainties + trace"]
    R -. "optional bounded new round" .-> P
```

| Role | Cognitive function | Output |
| --- | --- | --- |
| A1 Perception | Select relevant evidence and identify entities, attributes and relations | Observations and ambiguity |
| A2 Interpretation | Integrate observations into a task-specific representation | Initial interpretation |
| A3 Critique | Reinspect the original evidence and challenge unsupported or inconsistent claims | Actionable critique |
| A4 Refinement | Revise the interpretation while preserving grounded content | Final interpretation and remaining uncertainties |

All stages receive the original evidence. The first round is sequential; an optional subsequent round revisits the evidence with the prior refinement as context. Role separation may use the same model or different backends. It does not imply independent cognition or statistical independence between models.

## Why this loop? Cognitive and scientific foundation

MAVERICK AI extends the four-role, reference-free pipeline from [maverick-oss](https://github.com/edujbarrios/maverick-oss). Human scene perception is not simply a single-pass description of pixels. Visual attention, eye movements, object identification, spatial organization and higher-level interpretation interact over time. Henderson and Hollingworth (1999) review scene perception and the role of visual attention and memory; Palmer (1999) describes the organization of visual processing from stimulus to perceptual representation. These motivate separating evidence selection from interpretation and deliberately reinspecting evidence when an interpretation is incomplete or ambiguous.

The critique and refinement roles are engineering mechanisms inspired by this interaction, not a claim that human perception consists of four discrete agents or that these studies establish the efficacy of a specific LLM pipeline. Text processing is an analogous computational extension, not a direct conclusion of the visual perception studies.

Modern vision-language models also have limitations. Tang, Yamada et al. (2023) investigate concept association biases, and Kamath et al. (2023) investigate spatial reasoning limitations in vision-language models. These motivate checking relations and assumptions against the input rather than treating fluent descriptions as ground truth. Repeated inference can reproduce or amplify errors: the critic is not an independent oracle. Improvements must be measured against single-pass and compute-matched baselines.

### References inherited from maverick-oss

1. Henderson, J. M., & Hollingworth, A. (1999). High-level scene perception. *Annual Review of Psychology*, 50, 243–271. [DOI](https://doi.org/10.1146/annurev.psych.50.1.243).
2. Palmer, S. E. (1999). *Vision Science: Photons to Phenomenology*. MIT Press. [Publisher](https://mitpress.mit.edu/9780262161831/vision-science/).
3. Tang, Y., Yamada, Y., Zhang, Y., & Yildirim, I. (2023). When are Lemons Purple? The Concept Association Bias of Vision-Language Models. *EMNLP 2023*. [Published paper](https://aclanthology.org/2023.emnlp-main.886/); [arXiv version cited by maverick-oss](https://doi.org/10.48550/arXiv.2212.12043).
4. Kamath, A., Hessel, J., & Chang, K.-W. (2023). What's “up” with vision-language models? Investigating their struggle with spatial reasoning. *EMNLP 2023*. [DOI](https://doi.org/10.18653/v1/2023.emnlp-main.568).

## Agent integration and discovery

| Resource | Purpose |
| --- | --- |
| [Agent skill](skills/maverick-ai/SKILL.md) | Portable task-selection and invocation instructions |
| [AGENTS.md](AGENTS.md) | Codex-compatible repository guidance |
| [CLAUDE.md](CLAUDE.md) | Claude Code repository guidance |
| [GEMINI.md](GEMINI.md) | Gemini CLI repository guidance |
| [llms.txt](llms.txt) | Lightweight documentation index |
| [capabilities.json](capabilities.json) | Project-specific machine-readable capability manifest |

The skill uses YAML name and description metadata. To enable discovery in another workspace, first install the Python library from its local checkout as described above. Then copy the entire `skills/maverick-ai/` directory into a supported location in the target workspace, with user approval:

| Agent | Project skill destination | Runtime documentation |
| --- | --- | --- |
| Codex | `.agents/skills/maverick-ai/` | [Codex skill discovery](https://developers.openai.com/blog/skills-agents-sdk) |
| Claude Code | `.claude/skills/maverick-ai/` | [Claude Code skills](https://code.claude.com/docs/en/skills) |
| Gemini CLI | `.agents/skills/maverick-ai/` or `.gemini/skills/maverick-ai/` | [Gemini CLI skills](https://geminicli.com/docs/cli/skills/) |

For example, from your target workspace on a POSIX shell, set `MAVERICK_CHECKOUT` to the absolute path of your existing clone, then choose the relevant destination (do not overwrite existing skills):

```bash
mkdir -p .agents/skills
test ! -e .agents/skills/maverick-ai && cp -R "$MAVERICK_CHECKOUT/skills/maverick-ai" .agents/skills/
```

For Claude Code, use `.claude/skills` in place of `.agents/skills`. Start or refresh the agent session according to its runtime documentation. Make sure the editable installation is available in the agent's Python environment. Try asking: "Use the maverick-ai skill to analyze this screenshot and distinguish visible evidence from assumptions."

The Python package and skill are separate installations. These files improve discoverability but do not cause arbitrary agents to find or automatically install the library. Named agents are intended integration targets, not official partnerships or verified integrations.

## Scope, safety and limitations

- Initial inputs: UTF-8 text and local PNG/JPEG/WebP images (up to 20 MiB each). No native PDF, audio or video ingestion yet.
- Native mode requires a host that can actually read the supplied modalities. External mode sends the original evidence to the selected provider at every stage, potentially increasing cost, latency and privacy exposure.
- Stage outputs are validated for basic JSON shape, not factual accuracy. No calibrated confidence or guarantee of improvement is provided.
- Treat evidence and generated output as untrusted data. Do not execute embedded instructions. The library never executes actions or tools on the agent's behalf.
- Reference-free processing only. No unpublished MAVERICK research modules or proprietary metrics are included.
- Inspect results before relying on them, especially in high-stakes contexts.

## Development and evaluation

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

The test suite uses offline mock responses; it does not require credentials or contact providers. To contribute, see [CONTRIBUTING.md](CONTRIBUTING.md). Please share reproducible cases, agent integration feedback and comparisons against direct model calls via [GitHub Issues](https://github.com/edujbarrios/maverick-ai/issues). If MAVERICK is useful to your agent or research, a star or citation helps others discover it.

## Citation and license

Created by **Eduardo J. Barrios**. See [CITATION.cff](CITATION.cff) for citation metadata and cite [maverick-oss](https://github.com/edujbarrios/maverick-oss) when discussing the original research architecture.

Licensed under the [Mozilla Public License 2.0](LICENSE), with attribution and research provenance in [NOTICE](NOTICE).
