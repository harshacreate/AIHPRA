# Research questions and gaps

These are candidate gaps relative to the reviewed sources and the existing implementation. They are not claims of priority or literature-wide novelty.

| Direction | Originality and difficulty | Data and compute | Measurement and publication outlook |
|---|---|---|---|
| Budgeted selection of scoped observations | Moderate application-specific opportunity, moderate difficulty | Synthetic source records, CPU only | Compare coverage, errors and weighted cost. A pilot is feasible |
| Release-to-release comparability | Narrow opportunity, moderate difficulty | Paired authorized release captures are scarce, CPU only | Measure false fix declarations under changed routes and context. Independent captures would strengthen a paper |
| Abstention under distribution shift | Established methods, higher evaluation difficulty | Multiple independently collected domains are needed | Measure risk at coverage and calibration under shift. Synthetic evidence alone is weak |

The first direction fits the existing evidence contract and can be evaluated without external systems. The method combines a scope gate, empirical conditional estimates and a finite-budget decision policy. These ingredients are established. The contribution is their explicit operationalization and controlled comparison for this project.

## Questions and hypotheses

The primary question is whether adaptive selection reduces weighted decision loss compared with a static order trained on the same cases and budget. The hypothesis is that adaptation lowers loss. The held-out pilot did not support it.

A secondary question is whether conditioning on an environment regime improves the adaptive policy. Compare the policy with its no-regime ablation. Another question is how coverage and error change as the budget and confidence threshold vary. Results are reported rather than treated as preselected wins.

## Method

For a case, let y be whether its claim is true and let a queried source return support, contradiction or unusable evidence. Evidence is unusable when its scope, capture, kind or completeness does not match the contract. At each state the policy compares abstention, permitted decisions and the estimated expected cost of another query. It uses empirical conditional frequencies with smoothing and a pooled fallback for small cells.

The loss is 12 times a wrong decision plus 1 times abstention plus 0.035 times source cost. Source costs are primary 2, replica 1, archive 1 and review 3. The default budget is 5 and the confidence threshold is 0.90. These are modeling assumptions and are not measured operational costs.

The training set determines source order and conditional estimates. The test set is held out by family. The experiment compares fixed order, trained static order, adaptive selection, a no-regime ablation and full consensus. Full consensus uses all 7 cost units and is an unconstrained reference. A paired family bootstrap describes uncertainty in the loss difference. Repeated splits reuse cases and are not independent replications.

## Limitations

The generator encodes source reliability and dependence by design. Five test families cannot establish broad external validity. Confidence estimates are smoothed heuristics, and the study has no independent labels or real deployment observations. The pilot is exploratory. A confirmatory study needs a preregistered protocol, independently labeled authorized captures and a fresh test set.
