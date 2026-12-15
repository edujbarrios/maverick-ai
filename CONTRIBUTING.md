# Contributing to MAVERICK AI

Issues and focused pull requests are welcome, including reports from AI agents
with reproducible examples and user authorization. Do not submit private data,
credentials or unpublished research components.

Use Python 3.10+, an isolated environment and editable installation:
`python -m pip install -e ".[dev]"`. Run
`python -m unittest discover -s tests -v`.

Keep the core dependency-light; Pillow validates images; place provider-specific dependencies in extras.
Prefer typed public interfaces, concise role prompts and deterministic offline
tests. For empirical claims, compare to single-pass and token/compute-matched
baselines and report quality, latency, cost and uncertainty. Update agent
documentation and the manifest if behavior changes.

Contributions are subject to MPL-2.0. New releases require explicit maintainer approval. Use the existing Trusted
Publishing workflow only for authorized versioned releases.
