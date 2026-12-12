# Engineering pilot results

Reference execution on an Apple M5 with 24 GiB host memory, using Linux arm64 Docker, a 768 MiB container limit and the bundled quantized CPU graph. The machine-readable file retains package versions, configuration, decision traces, timing and content hashes. The desktop directory has no Git commit. Executable source is identified by a content digest.

## Header-policy agreement

The 31 MDN fixtures were visible during development. A reference failure is positive. These are configuration-policy labels. Ground truth for exploitability was unavailable.

| Family | n | TP | FP | FN | TN | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| framing | 7 | 3 | 1 | 0 | 3 | 0.75 | 1.0 | 0.8571 | 0.25 |
| hsts | 5 | 4 | 1 | 0 | 0 | 0.8 | 1.0 | 0.8889 | 1.0 |
| nosniff | 5 | 3 | 0 | 0 | 2 | 1.0 | 1.0 | 1.0 | 0.0 |
| referrer | 14 | 7 | 1 | 0 | 6 | 0.875 | 1.0 | 0.9333 | 0.1429 |
| Current rules | 31 | 17 | 3 | 0 | 11 | 0.85 | 1.0 | 0.9189 | 0.2143 |
| Missing-header baseline | 31 | 3 | 1 | 14 | 13 | 0.75 | 0.1765 | 0.2857 | 0.0714 |

All 31 external cases received a decision. Omitting one entire header family at a time gave F1 values from 0.903 to 0.933. These four related families do not supply a population confidence interval. The separate authored HTTP stress pilot matched 18/18 expected outcomes, with applicability counts {'assessed': 11, 'inapplicable': 3, 'unassessed': 4}.

## Structured verification and ablations

The 13 authored interventions share one base trace. The five-class diagnostic and the binary accept/withhold comparisons answer different questions. A withheld answer includes contradictions and unknowns. The script reports the full confusion matrices in JSON.

| Policy | Correct accept/withhold | Macro-F1 |
|---|---:|---:|
| firstFailure | 9/13 | 0.675 |
| structured | 13/13 | 1.000 |
| nliOnly | 7/13 | 0.512 |
| firstFailurePlusNLI | 9/13 | 0.639 |
| structuredCriticPlusNLI | 12/13 | 0.876 |
| withoutScope | 11/13 | 0.819 |
| withoutCitation | 12/13 | 0.902 |
| withoutContradiction | 11/13 | 0.819 |
| withoutCritic | 10/13 | 0.745 |
| forceDecisions | 4/13 | 0.291 |

The structured multi-label judgment matched 13/13 expected outcomes. The multi-fault mutation recorded retrieval_gap, scope_drift, truncated. Feature-removal rows mask the named diagnostic before adjudication; they do not retrain any model. Force-decisions accepts unresolved claims and only withholds direct contradictions. The NLI-only arm sees supplied text. The structured arm also sees trusted fixture fields, so this comparison cannot rank general model intelligence.

## Retrieval and selective language decisions

| Retrieval method | Queries | Recall@1 | Recall@3 | MRR |
|---|---:|---:|---:|---:|
| BM25 | 13 | 0.846 | 0.923 | 0.894 |
| LSA | 13 | 0.462 | 0.846 | 0.648 |

Each authored query has one intended passage. LSA uses six latent dimensions of the local corpus. BM25 remains the live retriever.

Nine calibration examples cover cookies, framing and MIME. The nine evaluation pairs cover transport, policy and external resources. Families were assigned before inference. The harness selects the threshold from calibration before accessing evaluation examples. The predeclared rule selected 1.01 (1.01 means abstain on all). It accepted 0/9 with accepted-case error undefined. The historical 0.70 engineering cutoff accepted 7/9 and made 2 errors. The interface keeps the historical model advisory.

| Evaluation threshold | Accepted / 9 | Errors among accepted | Coverage |
|---:|---:|---:|---:|
| 0.5 | 7 | 2 | 0.778 |
| 0.6 | 7 | 2 | 0.778 |
| 0.7 | 7 | 2 | 0.778 |
| 0.8 | 6 | 1 | 0.667 |
| 0.9 | 6 | 1 | 0.667 |
| 0.95 | 6 | 1 | 0.667 |
| 1.01 | 0 | undefined | 0.000 |

## Runtime and regression evidence

Across the 18 NLI pairs, median latency was 4.89 ms and p95 was 59.32 ms, including initial loading in the sample. Twenty fixture assessments at concurrency two had median 2.61 ms and p95 3.80 ms. Peak process memory was 456.2 MiB. The ONNX file contains 87,377,068 bytes. The harness recorded 0.619 wall seconds and 0.806 process CPU seconds. Network, inbox and browser latency are outside this measurement.

Fixture comparison outcomes: repair {'persistent': 3, 'improved': 1, 'unchanged': 5}, regression {'persistent': 3, 'regressed': 1, 'unchanged': 5}, and lost route {'incomparable': 9}. Separate tests exercise cancellation, invalid routes, model unavailability and interrupted jobs. Production failure rates, human adjudication, model-tool prompt-injection success and calibrated exploit probabilities remain unmeasured.

## Reproduce

From the project root, run the following after building the image. Repeating on another platform can change quantized scores and timing.

~~~sh
docker compose build studio
docker run --rm --network none --read-only --tmpfs /tmp --memory 768m -v "$PWD/benchmarks/pilot:/out" aihpra-studio-studio python -m scripts.benchmark --out /out/replay.json
python3 scripts/describe_benchmark.py benchmarks/pilot/replay.json /tmp/assurance-results.md
~~~

[Machine-readable reference run](results.json) · [Fixed language and retrieval design](design.json) · [HTTP stress cases](http.json)
