# Distinction study 1

## Same-case verifier comparison

Each method received the same 324 frozen, AI-assisted synthetic traces. These are the existing challenge cases. The held-out developer-app study has no observations. An abstention is an available insufficient, conflicting or out-of-scope judgment. An unavailable neural projection is counted separately and remains in the full denominator. The fault column is exact set equality, including the empty set.

| Method | Unsupported accepted / 252 | Supported retained / 72 | Abstained / available | Unavailable / 324 | Correct judgments / 324 | Exact fault sets / 324 |
|---|---:|---:|---:|---:|---:|---:|
| Citation matching | 198 | 72 | 54/324 | 0 | 126 | No fault set emitted |
| Frozen structured verifier | 0 | 72 | 234/324 | 0 | 324 | 252 |
| Current structured verifier | 0 | 72 | 234/324 | 0 | 324 | 324 |
| Neural only, Linux arm64 | 109 | 36 | 93/288 | 36 | 75 | No fault set emitted |

The two structured versions agree on every publish-or-withhold decision in this challenge. The historical verifier added generic insufficient_evidence to the specific fault in four recipes: no-observation, other-control, guidance and old-and-uncertain. Each appeared 18 times. The current prerequisite checks suppress the downstream value diagnosis when citation, observation kind or context already invalidates that comparison. The underlying judgments remain unresolved in all 72 cases. The current ungated and gated policies both reported **0/60 erroneous releases** in the separate unmodified cohort.

[All 1,296 paired method rows](docker/paired.csv) · [Machine-readable denominators](docker/summary.json)

## Previously reserved synthetic application families

All four methods received the same eight cases from four whole applications reserved in the frozen family split. The original five-way judgments and split predate this evaluation. Supplementary exact fault-set references were fixed before running the four-way comparison. They are curator-authored. The field study remains pending.

| Method | Unsupported accepted / 6 | Supported retained / 2 | Abstained / 8 | Unavailable / 8 | Judgments correct / 8 | Exact diagnoses / 8 |
|---|---:|---:|---:|---:|---:|---|
| Citation matching | 6 | 2 | 0 | 0 | 2 | No fault set emitted |
| Frozen structured | 0 | 2 | 5 | 0 | 8 | 5 |
| Current structured | 0 | 2 | 5 | 0 | 8 | 7 |
| Neural only, Docker | 3 | 2 | 1 | 0 | 3 | No fault set emitted |

The current verifier correctly withheld the claim on the partial photography page, but returned generic insufficient evidence where the supplementary reference calls for truncation. This is a concrete diagnosis failure outside the 324-row challenge. [All 32 paired rows](docker/family-holdout.csv) · [Supplementary fault reference](family-faults.json)

## Nine-control comparisons

The 45-case protocol was saved with SHA-256 `528d5b9bb9dec5b6a8544de0bef26aa0a8cd93c60165bf2f4a1a9b03c4cdd517` before scoring. Each control has a repair, regression, 404, partial capture and persistent deficiency. Every row compares actual in-memory response assessments with the same scope rules used in the Studio. The previous 15-case nosniff study is frozen separately.

| Endpoint | Result |
|---|---:|
| Policy states matching the design | 45/45 |
| Missed underlying repairs | 1/9 (TLS origin changed) |
| Missed comparable repairs | 0/8 |
| False improvements among underlying nonrepairs | 0/36 |
| Correctly identified comparable regressions | 8/8 |
| Incomparable cases | 20/45 (nine missing routes, nine partial captures, two TLS origin changes) |

The HTTP-to-HTTPS migration is a real change to the configured transport in the fixture. Enforcing equal origins withholds it as incomparable; the reverse migration is likewise withheld. Counting only eligible repairs would hide that coverage cost. Each status is derived from a controlled response pair. There are no field deployments in this study.

[Protocol and response definitions](transitions-design.json) · [Individual comparisons and reasons](docker/transitions.csv)

## Platform sensitivity

On arm64, both runtimes used Python 3.12.16, ONNX Runtime 1.32.0, the same quantized DeBERTa revision and CPU provider. Among 1,296 method/case rows, only the neural judgment for case 240 differed. Both models ranked contradiction first. Docker scored 0.6972 (abstention at cutoff 0.70); native macOS scored 0.8342 (contradicted). The cookie claim cited a mixed-content observation. The structured reference and combined result were insufficient-evidence on both runtimes, so neither released the claim. The observed difference does not isolate a kernel or numerical cause.

[Docker versions, checksum and neural pair](docker/case-240.json) · [Native macOS record](macos/case-240.json)

Reproduce from the Studio folder with `sh scripts/evaluate.sh` and `python3 scripts/case_parity.py benchmarks/reviewer benchmark-runs/latest`. Then run `sh scripts/evaluate_distinction.sh` and `python3 scripts/case_parity.py benchmarks/distinction/docker benchmark-runs/distinction transitions.csv paired.csv family-holdout.csv`. For the native probe use `python -m scripts.distinction_study /tmp/aihpra-native --probe-only` in a matching environment.
