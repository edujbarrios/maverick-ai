# SPDX-License-Identifier: MPL-2.0
"""Use an authorized OpenAI-compatible model with image support if needed."""
import os
from maverick_ai import Cognition, Evidence, OpenAIBackend

engine = Cognition(OpenAIBackend(os.environ["MAVERICK_MODEL"]))
result = engine.process(inputs=[Evidence.text("The sample report mentions an outage.")],
                        task="Distinguish evidence from assumptions.")
print(result.to_dict())
