# AIHPRA Research Benchmark v1.0

## Purpose

This synthetic dataset evaluates whether a claim about one captured context is supported by recorded observations. It contains 1,200 cases across 30 generated families and three regimes. It is intended for offline policy comparison, not for evaluating real websites or estimating real incident rates.

## Composition and splits

The frozen JSONL files in datasets/aihpra-research-v1.0 contain 800 training, 200 validation and 200 test cases. Families do not cross splits. Each case contains a Boolean claim, a synthetic ground-truth value and four source records. A source may be unavailable, incomplete, stale, out of scope or incorrect. Errors and outages can be correlated.

The target is whether the claim matches the generated truth. Observations are generated from the same latent truth with source-specific error rates. This is a simulation assumption. It does not represent independent human annotation.

## Generation and validation

Run the commands in REPRODUCIBILITY.md. The generator seed is 20261220 and the split seed is 17. The quality report records row counts, source outcomes and SHA-256 hashes. See the [dictionary](datasets/aihpra-research-v1.0/DATA_DICTIONARY.md) and [labeling guide](datasets/aihpra-research-v1.0/LABELING.md).

## Risks and limitations

The data contains no real users, credentials or operational payloads. Family separation prevents exact family overlap. It cannot establish independence from the shared generator. The source types, costs and reliability are hypothetical. The study should not be used to make decisions about real systems.

## Distribution

The generated data is proposed for release under CC0 1.0 where the project owner has the rights to dedicate it. See [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Obtain owner approval before external distribution. No dataset has been uploaded.
