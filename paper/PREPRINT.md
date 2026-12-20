# Budgeted Review of Scoped Security Evidence

## An exploratory synthetic study

Security reviewers need to distinguish a supported claim from one based on an unrelated or incomplete observation. We evaluate a policy that selects recorded observations within a budget and can abstain. The policy uses smoothed conditional frequencies estimated on training families. The full method, equations, architecture and citations appear in [main.tex](main.tex).

## Evaluation

AIHPRA Research Benchmark v1.0 contains 1,200 synthetic cases across 30 families. Five families containing 200 cases form the primary test split. The study compares fixed order, a trained static order, adaptive selection, a no-regime ablation and full consensus. Full consensus uses more than the default budget.

| Method | Coverage | Wrong decisions | Mean cost | Mean loss |
|---|---:|---:|---:|---:|
| Fixed order | 92.0% | 9 | 1.84 | 0.6844 |
| Trained static | 98.5% | 0 | 3.12 | 0.1242 |
| Naive Bayes | 98.5% | 0 | 3.12 | 0.1242 |
| Adaptive | 94.0% | 1 | 3.13 | 0.2296 |
| No regime | 96.0% | 0 | 3.17 | 0.1508 |
| Full consensus | 92.5% | 0 | 7.00 | 0.3200 |

## Interpretation

The adaptive policy had higher weighted loss than the trained static order. A paired family bootstrap gave a difference of 0.10535 with a descriptive interval from 0.0157 to 0.25825. Only five families were available. The interval does not capture uncertainty about the generator or real deployments.

The study is exploratory. The naive Bayes baseline was added after the initial test results were inspected. Costs and source reliability are assumed, labels are generated, and independent validation is absent. Future work should use independently reviewed, authorized evidence and a fresh test set. Reproduction instructions are in [REPRODUCIBILITY.md](../REPRODUCIBILITY.md), with references in [references.bib](../research/references.bib).

## Release status

This is an unsubmitted draft. Authorship, affiliation, contribution statements, rights and the final venue format require review before public release.
