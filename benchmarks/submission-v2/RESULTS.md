# Submission study 2 · partial response evidence

| Cohort | Method | Measured outcome | Interpretation |
|---|---|---|---|
| Eight reserved synthetic application cases, published distinction edition | Halluscope 3 | Exact faults 7/8; release judgments 8/8. | Published result. The photography slide motivated the change. |
| Same eight cases after the fix | Halluscope 3.1 | Exact faults 8/8. | Development replay. The photographer's case is now a regression test. |
| Twelve new authored response fixtures | HTTP controls 3.1, Halluscope 3.1 | Values 12/12, judgments 12/12, exact fault sets 12/12. | A separate synthetic boundary test, with no independent labels or field-performance estimate. |
| Sixty clean releases, published study | Ungated and structured | 0 incorrect out of 60 released in each arm. | This cohort supplies no evidence of error reduction. |
| Prospective developer-owned apps | Ungated and gated on the same held-out claims | Zero enrolled applications and zero held-out field cases. | Ordinary-release benefit, reference agreement and end-to-end parser accuracy are unmeasured. |

The new fixture design was saved before changing the assessor. Its SHA-256 is `9894aa252b8e6635e1e211ffeb4e61f9b47fbcbb135280340cfe2c4a008ed0f5`. It includes observable insecure resource references in partial HTML, indeterminate prefixes, full documents, headers, HTTP transport, an unsuccessful response and a non-HTML response. The individual observations, withheld judgments and diagnoses can be checked against the [design](fresh-design.json), [case table](fresh-cases.csv) and [Docker measurements](results.json).

**Root cause.** The resource parser knew whether it had received a complete body. Its result carried the control, value and display text to the trace builder. After a partial capture yielded unknown, only the prose identified the prefix. The verifier saw an unassessed observation and emitted generic insufficient evidence. The parser now attaches a typed truncation flag only when the missing suffix prevents the conclusion. A visible HTTP resource on an HTTPS page or an unpinned external script already establishes the adverse observation. These facts can be released from a prefix. Response headers, non-HTML bodies, parsing failures and unsuccessful status codes keep their own semantics.

**Versioned reproduction.** From the project root:

```sh
sh scripts/verify.sh
sh scripts/evaluate.sh
python3 scripts/case_parity.py benchmarks/reviewer benchmark-runs/latest
sh scripts/evaluate_distinction.sh
python3 scripts/case_parity.py benchmarks/distinction/docker benchmark-runs/distinction transitions.csv paired.csv family-holdout.csv
sh scripts/evaluate_submission.sh
python3 scripts/case_parity.py benchmarks/submission-v2 benchmark-runs/submission-v2 fresh-cases.csv
```

The two historical commands load the digest-checked evaluator code from the published Distinction Assessment archive (SHA-256 `cd488925fd76e1dbba541eea27097f2611d17967f640d20fb5c5d98252cec8b1`). The evaluator subprocess uses that code with the archived data and model. The submission command runs the installed implementation. New reports record verifier and rule versions. Comparisons across a version change withhold incompatible judgments.

**Platform exception.** In the published case 240 replay the neural contradiction score was 0.6972 in Docker and 0.8342 on native macOS, with a 0.70 cutoff. The cited observation concerned mixed content and the claim concerned cookies. Both combined decisions withheld the claim. [Docker record](../distinction/docker/case-240.json) · [Native record](../distinction/macos/case-240.json)
