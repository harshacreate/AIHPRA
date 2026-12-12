# Capstone results

81/81 designated response values matched the authored configuration labels. The original release matched 79/81.

Ungated and gated report errors were 0/60 and 0/60. Supported retention was 60/60. Strict error reduction target met: False.

| Method | Correct / 324 | Macro-F1 | Decisive judgments | Errors among decisive |
|---|---:|---:|---:|---:|
| citation-match | 126 | 0.204 | 270 | 198 |
| without-scope-context | 234 | 0.720 | 144 | 54 |
| starting-release | 324 | 1.000 | 90 | 0 |
| value-only | 108 | 0.284 | 270 | 198 |
| structured | 324 | 1.000 | 90 | 0 |
| nli-only | 75 | 0.280 | 195 | 141 |
| combined | 288 | 0.908 | 54 | 0 |
| without-abstention | 90 | 0.169 | 324 | 234 |
| without-scope | 270 | 0.861 | 126 | 36 |
| without-citation | 288 | 0.927 | 126 | 36 |
| without-conflict | 306 | 0.778 | 108 | 18 |
| without-critic | 252 | 0.667 | 144 | 54 |

Exact fault-set agreement: 324/324. Original release: 252/324.

Grouped language holdout: 0 errors among 0 accepted of 12 cases, threshold 1.01.

At the operational 0.70 cutoff, free-text replay made 2 errors among 8 accepted cases. At the development-selected abstain-all fallback, accepted-case risk is undefined.

Four held-out application families gave 8/8 matching response values and 8/8 matching designated evidence-link judgments. See application-groups.csv for each case.

Warm assessment p50/p95: 1.338/1.397 ms over 80 responses. Per-process peak RSS: 461.52 MiB.

See results.json for confusion matrices, per-control metrics, calibration, counts and control-cluster intervals. An undefined ratio is null. Macro-F1 counts absent predictions as zero. Unscorable NLI cases remain unavailable in the full-suite denominator. Common-input scores are reported separately. Each warm NLI timing is a unique rendered input. Errors.csv lists every failed structured, historical, neural and combined challenge prediction.

Synthetic scenario and wording families are correlated. Eligible release comparisons exclude undetermined candidate claims. Evidence and claim may share the same incorrect parse. The data do not establish error reduction on deployed applications.

Comparator regression cohort: 15/15 expected transitions. False improvements: 0/13 cases with no expected improvement.

| Challenge method | Unsupported accepted / unsupported tested | Supported retained / supported tested | Abstained / scorable |
|---|---:|---:|---:|
| citation-match | 198/252 | 72/72 | 54/324 |
| without-scope-context | 54/252 | 72/72 | 180/324 |
| starting-release | 0/252 | 72/72 | 234/324 |
| value-only | 180/252 | 54/72 | 54/324 |
| structured | 0/252 | 72/72 | 234/324 |
| nli-only | 109/252 | 36/72 | 93/288 |
| combined | 0/252 | 36/72 | 270/324 |
| without-abstention | 180/252 | 72/72 | 0/324 |
| without-scope | 36/252 | 72/72 | 198/324 |
| without-citation | 36/252 | 72/72 | 198/324 |
| without-conflict | 18/252 | 72/72 | 216/324 |
| without-critic | 54/252 | 72/72 | 180/324 |

The citation-match baseline releases if exactly one cited record has the claimed control. It ignores value, scope, completeness and observation kind. The joint ablation disables direct scope and capture checks while retaining the comparable-evidence critic. Unavailable NLI input remains in the release denominator and is excluded from the scorable abstention denominator.
