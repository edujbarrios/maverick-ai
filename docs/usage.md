## Quick start

Install the official alpha from PyPI in an isolated Python environment:

```bash
python -m pip install maverick-ai
```

### Editable source installation

Requires Python 3.10 or later. Use an isolated environment.

```bash
git clone https://github.com/edujbarrios/maverick-ai.git
cd maverick-ai
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
maverick-ai --help
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Pillow is used for validating local images; no model SDK is required in native mode. Use the editable install for development.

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

Install the optional provider adapter:

```bash
python -m pip install "maverick-ai[openai]"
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


## Local sessions (recommended)

```bash
maverick-ai start --session analysis.json --image scene.png --task "Analyze the scene"
maverick-ai step --session analysis.json --response response.json
maverick-ai result --session analysis.json
```

Submit a JSON stage record with round, stage and output (see the stateless example above). Each step returns the next request or the completed result. The library stores evidence, fingerprints and stage history locally. Use a new private file in a trusted workspace, do not edit it, and delete it when no longer needed. An exclusive sidecar lock rejects concurrent cooperating writers; if a process crashes, a stale `.SESSION_FILENAME.lock` may remain. Only remove that lock after verifying that no writer is active. The session itself is atomically replaced on successful steps. Symlinked session files are rejected. Fingerprints detect changes to original images between steps; they are not a security signature. Optional structured output fields: observations, inferences, contradictions, unsupported_claims (string arrays), evidence_refs (one-based IDs). The final result's structured field contains the refinement output, while trace preserves all stages. Missing optional fields remain empty; these are model-generated, not verified evidence.

## Machine-readable discovery

```bash
maverick-ai describe
maverick-ai schema stage-record
maverick-ai schema stage-output
```

These commands work offline and output JSON. A stage-record schema is intended for native `step` responses; a stage-output schema is intended for custom backends. Static schemas describe structure, while the engine also checks the active round/stage, actual input IDs and aggregate size limits. Python callers can use `maverick_ai.discovery.capabilities()` and `maverick_ai.discovery.schema(name)`.

## Skill installer

From the target workspace with the Python environment active:
```bash
maverick-ai install-skill --agent codex
# or --agent claude-code / --agent gemini
```

Use --workspace PATH to select a different existing workspace. The command refuses existing skill directories or symlinked destination components. Reload the agent according to its runtime docs. The package and skill are separate installations.

## Optional MCP (local stdio)

```bash
python -m pip install "maverick-ai[mcp]"
maverick-ai-mcp
```

Configure the host to launch the executable from the Python environment over stdio. The maverick_next tool takes task, inputs (objects with kind=text or image and value=text or authorized local path), optional history and rounds. It returns stage requests or results. The host performs inference and manages history. The OpenAIBackend adapter exposes last_usage (provider-reported token counts for the last request, or None). Do not expose this server remotely or grant it unauthorized file access. No external model calls are made. This is a generic MCP integration, not a verified integration with every named agent.
