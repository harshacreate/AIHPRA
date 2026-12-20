# Reproduce the evidence-budget study

## Requirements

Python 3.12 is the recorded reference environment. The offline generator and experiment use the standard library. The full studio requires the dependencies in requirements.txt or Docker Compose.

Run commands from the repository root.

    python3 -m scripts.validate_evidence_budget --output /tmp/aihpra-quality.json
    python3 -m scripts.generate_evidence_budget /tmp/aihpra-generated
    python3 -m experiments.run_evidence_budget --output /tmp/aihpra-results
    cmp benchmarks/evidence-budget-v1/results.json /tmp/aihpra-results/results.json
    cmp benchmarks/evidence-budget-v1/coverage.svg /tmp/aihpra-results/coverage.svg
    python3 -m unittest discover -s tests -p 'test_evidence_budget.py'

The test command also imports the Flask application and therefore requires the studio dependencies. The study can be profiled separately.

    python3 -m experiments.run_evidence_budget --output /tmp/aihpra-profile --profile

## Protocol

The frozen split uses seed 17. Additional splits use seeds 29, 43, 71 and 101. The generator uses seed 20261220. All tuning and static source ordering use training cases only. Validation and test metrics are reported separately. Sensitivity results are exploratory and must not be used to select a configuration on the test set.

The primary loss is 12 per wrong decision, 1 per abstention and 0.035 per queried cost unit. The paired bootstrap resamples whole test families 2,000 times with seed 20261220. Repeated splits reuse the same cases and are not independent experiments. The full-consensus reference uses 7 units, exceeding the default 5-unit budget.

The categorical naive Bayes baseline was added after the initial pilot test results were examined. Its smoothed likelihoods use training data only, and its source order and budget match the trained static comparator. This additional comparison is exploratory.

## Outputs

The results JSON contains coverage, support precision and recall, F1, false-positive and false-negative rates, Brier score, ten-bin expected calibration error, ROC-AUC, average precision, cost and loss. Abstentions count as missed support for recall and the false-negative rate. The confusion counts distinguish abstentions from decided errors.

The SVG is generated from the same results. The environment profile records one local run with tracing enabled. Latency and memory depend on hardware and should not be compared as exact reproducible values. The committed profile is not a general performance guarantee.

## Deployment

Use docker compose up --build --wait for the studio, then open the local address printed in compose.yaml. The research page is at /research/evidence-budget. Stop the stack with docker compose stop. Existing studio features have their own verification procedures in docs/VERIFICATION.md.

## Limits

Synthetic data and a small number of families limit external validity. The study does not verify live SAP systems or production websites. The method is an exploratory contribution and has not undergone independent peer review.
