# Evaluation (opt-in)

No live-model accuracy or performance claim has been established. The small
synthetic suite is a smoke benchmark, not a representative scientific dataset.
It creates actual PNG scenes and text cases with known answers. Cases test
objects, spatial relations, image/text agreement and conflicts, absent objects,
text contradictions, missing evidence and an instruction embedded in evidence.

Install with `python -m pip install -e ".[openai]"`. Choose an authorized
OpenAI-compatible multimodal model and set OPENAI_API_KEY and MAVERICK_MODEL.
Run `python benchmarks/run.py --confirm-provider --output benchmark-results.json`.
This sends the generated test evidence to that model and incurs API cost:
9 cases × 9 calls = 81 calls per repeat. Set `--repeats 2` (maximum 10)
for repeated trials; the condition order rotates across repeats. Aggregate
accuracy, mean wall time, total calls, token usage and estimated cost are
included alongside individual trial results. Do not execute live trials without
provider authorization and a suitable cost budget.

Three conditions use the same model: a single direct call, four generic
revision calls (same maximum output tokens per call as the loop, not a
guarantee of equal actual tokens), and MAVERICK's four cognitive stages.
All final answers are exact-match labels. The runner reports per-case correctness, elapsed wall time, call budgets and
actual token usage when returned by the provider. Optionally supply both
--input-usd-per-million and --output-usd-per-million to estimate costs from
those measurements; estimates omit discounts, cache pricing and other fees.
Missing measurements remain null. No credentials are
needed to run `python benchmarks/run.py --fixtures-only` for local checks.
For a paper, expand to independently annotated datasets, repeat trials,
measure actual token usage, blind evaluation where applicable, and report
uncertainty intervals. Never represent fixture-only checks as model results.
