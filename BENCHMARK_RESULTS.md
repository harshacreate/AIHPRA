Benchmark results
=================

Authored challenge
------------------

The [frozen rows](benchmarks/reviewer/judgments.csv) cover 324 traces, including 72 supported and 252 unsupported. Precision and recall refer to support. Macro F1 includes all five judgments. Only support and contradiction count as decisions. The abstention column includes unavailable inputs, including 36 for neural-only. The last two rows are new exploratory replays. The [analysis](benchmarks/review-v3/analysis.json) retains unrounded counts.

| Method | Kept /72 | Bad /252 | Precision | Recall | Macro F1 | Abstain | Coverage |
|---|---:|---:|---:|---:|---:|---:|---:|
| citation-match | 72 | 198 | 0.267 | 1.000 | 0.204 | 54 | 0.833 |
| without-scope-context | 72 | 54 | 0.571 | 1.000 | 0.720 | 180 | 0.444 |
| starting-release | 72 | 0 | 1.000 | 1.000 | 1.000 | 234 | 0.278 |
| value-only | 54 | 180 | 0.231 | 0.750 | 0.284 | 54 | 0.833 |
| structured | 72 | 0 | 1.000 | 1.000 | 1.000 | 234 | 0.278 |
| nli-only | 36 | 109 | 0.248 | 0.500 | 0.280 | 129 | 0.602 |
| combined | 36 | 0 | 1.000 | 0.500 | 0.908 | 270 | 0.167 |
| without-abstention | 72 | 180 | 0.286 | 1.000 | 0.169 | 0 | 1.000 |
| without-scope | 72 | 36 | 0.667 | 1.000 | 0.861 | 198 | 0.389 |
| without-citation | 72 | 36 | 0.667 | 1.000 | 0.927 | 198 | 0.389 |
| without-conflict | 72 | 18 | 0.800 | 1.000 | 0.778 | 216 | 0.333 |
| without-critic | 72 | 54 | 0.571 | 1.000 | 0.667 | 180 | 0.444 |
| minus-context | 72 | 18 | 0.800 | 1.000 | 0.914 | 216 | 0.333 |
| minus-context-and-conflict | 72 | 36 | 0.667 | 1.000 | 0.697 | 198 | 0.389 |

Control-cluster resampling gives neural unsupported acceptance 42.86% to 44.05%. Template resampling gives 18.65% to 67.86%. The hybrid recall interval is 50% to 50% by control and 0% to 100% by the four supported templates. Uniform structured success yields degenerate bounds. These patterns reflect test construction. The 324 rows do not represent 324 independent applications.

Ordinary releases and distinct cohorts
-------------------------------------

The earlier extractor released two wrong candidates among 60. After extraction changes, the ungated and structured arms each released all 60 correct eligible candidates out of 81. Their paired difference is zero. Comparing with the older extractor would confound verification and extraction. The 45 release transitions matched their authored policies. Eight of nine physical repairs were recognized. An HTTP to HTTPS change required a fresh baseline. The [eight reserved cases and twelve boundary cases](benchmarks/submission-v2/RESULTS.md) remain separate. Exact faults were 7/8 on the reserved run, 8/8 after correction on reused data and 12/12 on new authored cases.

Neural diagnostics
------------------

Both unrelated-conflict and reordered account for 18 lost supports each. A second route carries the opposite observation. The sentence conversion discards route and capture identities. Neural replay reports conflicting context, so the hybrid withholds the cited supported observation. There is no measured advantage over structured verification on this challenge.

The historical pair gate accepts non-neutral, complete top predictions at 0.70 or above. On six development examples the candidate thresholds 0.70, 0.80, 0.90 and 0.95 yield respectively 2/4, 1/3, 1/3 and 1/3 errors among decisions. No candidate with nonzero coverage made zero errors. A fallback that withholds everything decides 0/12 on test. The historical default errs on 2/8 decisions. Top-class correctness Brier score and five-bin expected calibration error are 0.31879 and 0.36242 on development, 0.22178 and 0.24625 on test. The hosted test values are 0.21919 and 0.24445. These tiny sets are diagnostic.

Case 240 uses a cookie statement and a passage about HTTP resource references. The citation fails. On CPU with ONNX Runtime 1.32.0 and the same input tensor digest, each setting repeated five times with identical scores at six decimals.

| Runtime | Optimizer off, 1 or 2 threads | Default, 1 or 2 threads | Default neural result |
|---|---:|---:|---|
| Native macOS ARM | 0.715583 | 0.834193 | Contradicted |
| Docker Linux ARM | 0.715583 | 0.697167 | Insufficient evidence |

The top class stays contradiction. The default scores straddle 0.70. Disabling graph optimization removes this gap in the tested runs. The responsible operator or kernel remains unknown. The [Docker probe](benchmarks/review-v3/docker-probe.json) and native analysis record the settings. The hybrid withheld the claim on both platforms. No inference setting was changed in production.

Performance on one Mac
----------------------

Apple M5, 10 logical cores, macOS 27.2.1 arm64, Python 3.12.16, NumPy 2.5.5, tokenizers 0.23.3 and ONNX Runtime 1.32.0. Five warm-ups per operation, serial calls, monotonic wall time, nearest-rank tails, process CPU divided by elapsed wall time and cumulative process peak resident memory. A multithreaded process can exceed 100% of one core.

| Operation | Version | Calls | p50 ms | p95 ms | p99 ms | Calls/s | CPU % | Peak MiB |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Guidance | before | 3000 | 0.05492 | 0.06033 | 0.07067 | 17895.91 | 99.92 | 31.8 |
| Guidance | after | 3000 | 0.00079 | 0.00088 | 0.00108 | 1145949.24 | 100.23 | 31.97 |
| Atlas | before | 500 | 1.17142 | 1.22433 | 1.24638 | 850.11 | 105.51 | 32.41 |
| Atlas | after | 500 | 0.56079 | 0.59383 | 0.61475 | 1774.74 | 111.39 | 32.58 |
| NLI replay | before | 120 | 4.20812 | 4.25762 | 4.32992 | 237.55 | 199.33 | 528.17 |
| NLI replay | after | 120 | 4.2286 | 4.27679 | 4.29621 | 236.5 | 199.17 | 527.39 |

Using the same [timing script](scripts/profile_local.py) on the original code at 0319755 and the revised implementation, the median Atlas call fell by 52%. The repeated lookup benefits from a warm cache. The neural replay includes encoding and postprocessing and shows no speedup. The 120-run p99 is sensitive to individual samples. These are local observations, not service capacity or network latency. Compare [before](benchmarks/review-v3/before.json) and [after](benchmarks/review-v3/after.json).

Run `python -m scripts.profile_local benchmark-runs/local.json` with the pinned requirements for native measurements. For the original checkout copy only the timing script into its scripts directory. Run `python -m scripts.review_study benchmark-runs/native.json` for the native probe. The complete suite writes fresh Docker results under benchmark-runs/review-v3 without replacing the archive. The [validation plan](RESEARCH_VALIDATION.md) covers the independent study.
