# Halluscope verification contract

An observation is a measured property of one captured response. A guidance passage describes a recommended control. Each report contains a typed atomic claim, the observation it cites, the retrieved guidance identifiers and the judgment that evaluated it. The parent capture supplies time, rule and collector versions, anonymous authentication context, route pseudonym and collection budgets. The graph contains typed nodes and directed edges, and the producer rejects unresolved identifiers.

## Decision policy

| Evidence condition | Judgment |
|---|---|
| The declared scope, route or capture differs | Out-of-scope |
| Applicable same-context observations have opposed values | Conflicting-evidence |
| The citation is missing, duplicated or references another control; the input is guidance-only, truncated or indeterminate | Insufficient-evidence |
| An otherwise sufficient, scoped measurement records the opposite value | Contradicted |
| A unique observed value and its context support the claim with applicable guidance | Supported |

The primary cause and the historical HS fingerprint remain available to old viewers. The ordered policy chooses a display judgment. All applicable defects and their reasons are retained alongside a versioned HS2 pattern. Patterns group similar cases. A finding ID identifies one finding in one capture. A supported claim can describe a real configuration problem and remain open for human review.

Compound input uses an explicit grammar of up to eight clauses joined by AND. Free-form prose belongs in the NLI panel. NLI performs local sentence-pair classification with a 256-token limit and a 0.70 historical advisory cutoff. Contradictory premises, weak scores and truncation can trigger abstention. The classifier cannot infer source identity from fluent language. Normative guidance never supplies a structured empirical observation.

## Failure gallery

| Case | Observable behavior | Design consequence |
|---|---|---|
| Wrong citation plus site-wide claim | The primary label hides other failed conditions | Keep multi-label diagnostics and their dependency on a resolvable citation |
| Swapped route with the same header | Language can remain plausible while the intended capture differs | Bind structured claims to a capture and route |
| Report-only CSP | A policy field exists while enforcement remains absent | Parse the enforcing and monitoring fields separately |
| Two disagreeing frame-option fields | Picking either field would conceal ambiguity | Mark the observation unassessed |
| A deployment returns 404 | A previously missing header can appear on the error response | Require comparable successful context before labeling a fix |
| Reversed cookie claim in historical generated text | Support from the same verifier can vary with its execution platform | Retain runtime, model revision, threshold and raw case inputs |
| Instruction-looking paragraph in a retrieved field | The deterministic interpreter makes zero tool calls | Exercise this as a data-boundary regression. An attached generative tool path has not been evaluated. |

## Retained legacy evidence

The 25 authored structured traces, 18 authored NLI pairs and 48 historical Qwen outputs remain available for regression and inspection. The study snapshots retain their original model revisions. They do not represent new generation runs. The engineering pilot measures the 2.0 implementation. The 2.1 frozen study records the current implementation and its matched historical baseline. [Capstone results](../benchmarks/capstone/RESULTS.md) [Pilot results](../benchmarks/pilot/RESULTS.md)

[Machine-readable report schema](report.schema.json). The producer additionally checks uniqueness and every graph edge, which a structural JSON schema alone cannot establish.

Studio 2.1 emits an evidence-digests/1 manifest with SHA-256 digests of the redacted observations, capture context and component versions. Snapshot import rechecks the digests and agreement between the observation graph and ledger. The manifest enables comparison to a trusted saved copy. Its contents alone cannot authenticate an untrusted report.

The release manifest lists supported claim IDs separately from withheld observations. A finding can remain open for human review after Halluscope supports the descriptive fact. A stale or incomplete v2 capture blocks value comparison. Duplicate observation identifiers cannot serve as independent counterevidence.

## Reviewer edition compatibility

Within assurance/2 reports that carry an evidence manifest, snapshot validation checks the finding-to-claim, capture-to-observation and claim-to-observation edges. It replays the submitted trace and verifies the stored judgment, release decision and partition of released and withheld claims. A manifest can detect inconsistent data against a trusted copy; it is not a signature establishing the author of an imported report.

The public collection method is fixed to GET. Anonymous context, route key, collector settings, successful response status, media, completeness, rules, corpus and verifier determine comparability. The selected header value is allowed to change. For unlisted media types, comparisons now use an installation-keyed normalized media token. A legacy unlisted type without a token has insufficient identity for comparison. Capture-level compatibility and control-level coverage are evaluated separately.

Model scores on GitHub Actions
------------------------------

The local Docker run and the [GitHub ARM run](https://github.com/harshacreate/AIHPRA/actions/runs/49028153996) produced different confidence scores on 6 of the 18 language examples. The largest difference was 0.0253. All labels and acceptance decisions were identical. The study excludes neutral predictions at every cutoff.

The local comparison uses the [original scores](../benchmarks/reviewer/language.csv). GitHub Actions checks the [hosted scores](../benchmarks/reviewer/github-arm64/language.csv) exactly. A regression test also checks that both tables agree on every field except the scores and give the same decisions at all four cutoffs.
