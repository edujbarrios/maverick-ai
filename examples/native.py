# SPDX-License-Identifier: MPL-2.0
"""Offline protocol demonstration; placeholder outputs are not real analysis."""
from maverick_ai import Cognition, CognitiveResult, Evidence

engine = Cognition()
inputs = [Evidence.text("The sample report mentions an outage.")]
history = []
while True:
    step = engine.next_step(inputs=inputs, task="Analyze the report", history=history)
    if isinstance(step, CognitiveResult):
        print(step.to_dict())
        break
    # Replace with the host agent's actual response to step.system_prompt,
    # step.task, step.inputs and step.context.
    history.append({"round": step.round, "stage": step.stage,
                    "output": {"content": f"Placeholder {step.stage}",
                               "uncertainties": ["Demonstration only"]}})
