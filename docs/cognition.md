# Cognitive and scientific foundation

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
3. Tang, Y., Yamada, Y., Zhang, Y., & Yildirim, I. (2023). When are Lemons Purple? The Concept Association Bias of Vision-Language Models. *EMNLP 2023*. [Published paper](https://aclanthology.org/2023.emnlp-main.886/); [2024 revised arXiv version cited by maverick-oss (Yamada et al.)](https://doi.org/10.48550/arXiv.2212.12043).
4. Kamath, A., Hessel, J., & Chang, K.-W. (2023). What's “up” with vision-language models? Investigating their struggle with spatial reasoning. *EMNLP 2023*. [DOI](https://doi.org/10.18653/v1/2023.emnlp-main.568).

