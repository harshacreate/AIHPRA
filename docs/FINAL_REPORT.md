AIHPRA Security Assurance Studio
================================

Evidence verification and release comparison for web applications

Final-year B.Tech project in Cyber Security, December 2026

01  Abstract and motivation
---------------------------

A developer updates a web page and its security warning disappears. Two explanations fit that observation. The release may have added the missing header, or the page may now return an error. A useful review must distinguish the two. AIHPRA records response evidence, checks individual claims and compares observations only under compatible conditions.

The project separates a measured property, the statement made about it and the decision to release that statement. Halluscope checks citation identity, applicability, scope, capture, value and counterevidence. A second policy compares two versioned snapshots. A local studio presents the evidence, the decision and what remains unknown.

On 324 authored challenge traces, structured verification kept all 72 supported claims and released none of 252 unsupported claims. Adding a pretrained language inference veto retained only 36. In a separate ordinary release replay, both the ungated and structured variants made zero errors among 60 releases. The available results therefore show behavior on constructed cases without establishing fewer real release errors. A prospective, blinded external evaluation is prepared. There are no independent field or usability results in this edition.

Problem statement and objectives

Given a claim, a cited observation and its context, decide whether the observation warrants that exact statement. Given two assessments, decide whether their difference justifies a change in review status. The objectives are to make unsupported inferences visible, explain abstentions, prevent lost coverage from appearing as a repair and measure the cost of each decision rule.

The scope is anonymous, passive response review in a controlled environment. A supported statement may describe an absent control. A report does not establish a site's overall safety, the effectiveness of every policy directive or the absence of vulnerabilities. All measurements for this edition used local fixtures, archived inputs or a local model.

02  Literature survey and research gap
---------------------------------------

Fact verification separates a claim from evidence that supports, refutes or fails to establish it. In FEVER, Thorne and colleagues study this problem using textual evidence [1]. AIHPRA applies a related distinction to a typed observation and separates incompatible context from insufficient and conflicting evidence.

FActScore evaluates factual precision at the level of atomic facts [2]. That motivates testing smaller statements rather than judging a whole report as a unit. Here the supported decomposition is deliberately restricted to explicit clauses. Free text does not acquire a measured observation just because it is plausible.

RAGAS evaluates retrieval-augmented generation, including faithfulness to context [3]. In this project retrieved guidance explains a control, while a separate observation establishes its measured value. A good retrieval result alone cannot authorize release. A stable route and capture identity may be decisive even when two sentences otherwise agree.

Selective classification studies the relationship between retained coverage and prediction risk [4]. Reporting both helps expose an unhelpful system that avoids every decision. Work on neural calibration [5] motivates measuring confidence against correctness. This project uses diagnostic estimates on a small archive and does not train a calibrator.

| Approach | Evidence unit | Question in this project |
|---|---|---|
| FEVER | Claim and evidence sentences | Does the cited observation establish the statement? |
| FActScore | Atomic fact | Can one faulty clause be withheld separately? |
| RAGAS | Retrieved context and generated answer | Does the cited passage describe a rule or a measurement? |
| Selective classification | Decision at a chosen coverage | How many valid claims does abstention cost? |
| AIHPRA | Observation, capture and comparison | Can a reviewer reproduce a release decision across versions? |

The practical gap is preservation of response identity and coverage during verification and comparison. The contribution is an inspectable implementation and a set of falsifiable tests. The studies above use different tasks and datasets. No numerical superiority over them is claimed.

03  System architecture and data flow
--------------------------------------

An anonymous fixture or explicitly authorized response enters a bounded collection layer. Control-specific functions turn it into typed facts. Guidance retrieval adds context. The verifier records a judgment and reasons. The application then builds the evidence graph and a release manifest. The user chooses whether to retain a baseline.

    Input             Processing                     Output
    Local response -> Capture -> Control facts ----> Observations
                                     |                    |
    Guidance corpus -> Retrieval ----+----> Claim and citation
                                                   |
    Optional language replay             Structured verification
                  |                                |
                  +--> Diagnostic comparison   Evidence graph
                                                   |
    Prior snapshot ----------------------> Release comparison

The Flask application separates routes, account sessions and workspace operations. The assessment core can run on fixed inputs without a browser or account. The ONNX inference model loads locally on demand. The public demonstration accepts no target and uses only three fixed examples. The full workspace requires authentication.

Sequence for a release comparison

    Reviewer       Studio        Assessment       Store
       |-- original ->|-- facts ----->|             |
       |              |<- report -----|             |
       |-- promote -->|-- validate and save ------->|
       |-- update --->|-- facts ----->|             |
       |              |<- report -----|             |
       |              |-- load owner baseline ----->|
       |              |<- prior snapshot -----------|
       |              |-- compare --->|             |
       |<- reasons ---|<- states -----|             |

The comparison does not silently replace the baseline. For example, moving from HTTP to HTTPS changes the origin. A developer must inspect that migration and deliberately promote the new baseline before comparing another HTTPS release.

04  Database design and operating boundaries
--------------------------------------------

SQLite uses foreign-key enforcement and write-ahead logging. Owner filters are necessary because assurance records use logical ownership keys. The application keeps a short transaction around job admission. It never holds that transaction open for the assessment.

| Relation | Key and purpose |
|---|---|
| users | Integer ID, unique email and password hash |
| sessions | Digest linked to user, workspace identifier and expiry |
| challenges and budgets | Expiring verification digests and request counters |
| deployments | User and page key identify a prior state summary |
| assurance_keys | Named local key material for stable identifiers |
| assurance_baselines | Owner and project select the promoted snapshot |
| assurance_history | Unique owner, project and capture identify retained snapshots |
| assurance_jobs | Job ID, owner, process boot ID, state and creation time |

Workspace requests check the session and any supplied workspace binding. The browser must use the configured origin for state changes. The local inbox is a development-only arrangement. Private study records live apart from the application database and public source.

A bounded queue admits five outstanding jobs to a two-thread pool. An immediate transaction serializes the recent-start count and queue insertion. Admission errors return a retryable response and free the slot. Pool rejection removes the in-memory entry and attempts a failed-state update. Runtime failure also drops the entry. Logs identify the failure phase without retaining a submitted URL or exception string.

A restart marks unfinished rows from an earlier boot interrupted. No external request is silently retried. If a failure also prevents a status write, recovery depends on storage becoming available and process restart. A cleanup pass expires in-memory entries after ten minutes, job rows after one day and saved history and baselines after thirty days. These are cleanup thresholds, not guaranteed deletion deadlines.

The deployment uses one application process because queue and active results are process-local. Multiple independent workers would require coordinated admission, durable leases and shared results. SQLite and process memory keep the local installation simple at the cost of horizontal scale.

05  Halluscope and the evidence graph
--------------------------------------

Let a claim be c = (control, value, scope, route, capture, citation). Each evidence item e has an identity, kind, control, value and context, plus coverage and truncation flags. Values are present, missing or unknown. Guidance identifiers form a separate set G.

In a current trace the cited item must exist exactly once, refer to the claimed control, represent an applicable observation and have the required capture context. The cited scope and route must match. A single response cannot support a site-wide statement. An unknown value or unusable prefix cannot establish a determinate claim. Counterevidence is comparable when it has a unique ID, the same control, scope, route and capture, assessed coverage, a known value and no truncation.

The directed graph connects a report to a capture and findings. A capture contains observations. A finding interprets a claim, the claim cites an observation and references guidance, and a judgment verifies the claim. A proposal refers to its finding. Distinct node identities let a reader follow a statement back to the exact evidence.

    Report --> Capture --> Observation <-- Claim <-- Judgment
       |                                     |
       +--> Finding -------------------------+--> Guidance
                ^
             Proposal

    verify(claim, observations, guidance)
        check retrieval and unique citation for the control
        collect all applicable context and coverage failures
        compare known values only when the evidence permits it
        find opposing values in comparable observations
        choose the first applicable judgment in the table
        keep every fault and release only a supported claim

| Priority | Condition | Judgment |
|---|---|---|
| 1 | Scope or route drift, or stale capture | Out of scope |
| 2 | Opposing comparable observations | Conflicting evidence |
| 3 | Any remaining fault besides a simple contradiction | Insufficient evidence |
| 4 | Known values oppose each other with no other fault | Contradicted |
| 5 | No faults | Supported |

Legacy traces retain their original context rules. Import checks graph links, versioned digests and replayed decisions. A checksum detects changes relative to a trusted reference. A party able to replace the files and their digests can defeat that comparison.

06  Retrieval, comparison and complexity
-----------------------------------------

For each distinct query token t in document d, let f be its count, L the document length, A the mean length, N the corpus size and n the number of documents containing t. The BM25 contribution is

    idf(t) = ln(1 + (N - n + 0.5) / (n + 0.5))
    k(d)   = 1.2 (0.25 + 0.75 L / A)
    score  = sum over t of idf(t) f 2.2 / (f + k(d))

The index precomputes frequencies and length factors. A bounded cache stores normalized corpus terms and ranked document IDs. Positive scores are sorted in descending order, preserving corpus order on ties. By default three results are returned. Retrieval contributes guidance only.

    compare(prior, current)
        validate both schemas and compare context fields
        for control in union of the two observation sets
            if contexts differ or response failed, mark incomparable
            else if current coverage is absent, mark unassessed
            else if prior observation is absent, mark new
            else if prior coverage is absent, mark unassessed
            else if status agrees, mark persistent review or unchanged
            else if current status is observed, mark improved
            else mark regressed

Context includes origin, route key, status, media, completeness, authentication, collection settings and component versions. Ambiguous media can prevent comparison. An HTTP 404 cannot turn an original finding into a repair. An improved presence check also says nothing about policy strength.

With T corpus tokens, construction is O(T). For q distinct terms and N documents, an uncached ranking takes O(Nq + N log N) after tokenization. A cache hit still pays for tokenization, key sorting and result construction. At most 256 rankings are retained. Auditing one claim uses expected linear work in the evidence and retrieved references with hashed identity counts. The graph uses O(V + E) space. Sorting K control keys in comparison costs O(K log K), with linear state evaluation. A language replay makes a forward pass per passage, up to four, with tokenizer length capped at 256. Its expensive model is unnecessary for structured-only review.

07  Experimental design and decision metrics
---------------------------------------------

Three questions guide the analysis. Does checking typed evidence reduce unsupported acceptance? Does an additional model veto improve that decision without losing valid claims? Can the comparison distinguish a repair from a change of evidence? A separate external study asks whether ordinary releases improve in practice.

The frozen challenge crosses nine controls with 18 templates and two reference values. It contains 72 supported and 252 other cases. The ordinary replay has 81 candidates and 60 determinate releases. A different set tests 45 response transitions. These denominators must stay separate. Historical predictions were preserved. Two context ablations and a runtime probe are exploratory analyses after examination of those data.

Let TP count supported releases, FP unsupported releases and FN supported claims lost. Precision = TP / (TP + FP). Recall = TP / (TP + FN). Unsupported acceptance divides FP by all unsupported inputs. Macro F1 averages 2TP / (2TP + FP + FN) for each of the five labels. Decision coverage counts support and contradiction divided by all inputs. The remainder includes unresolved and unavailable cases. A missing denominator is undefined.

| Method | Retained | Wrong releases | Precision | Macro F1 | Coverage |
|---|---:|---:|---:|---:|---:|
| Citation match | 72 | 198 | 0.267 | 0.204 | 0.833 |
| Value only | 54 | 180 | 0.231 | 0.284 | 0.833 |
| Earlier structured | 72 | 0 | 1.000 | 1.000 | 0.278 |
| Structured | 72 | 0 | 1.000 | 1.000 | 0.278 |
| Neural only | 36 | 109 | 0.248 | 0.280 | 0.602 |
| Combined | 36 | 0 | 1.000 | 0.908 | 0.167 |

The structured policy abstained on 234 traces. The combined policy abstained on 270. A perfect five-way score is compatible with low decision coverage because three labels intentionally withhold a firm determination. Neither structured version improved the challenge release count over the other.

08  Ablations, uncertainty and failure analysis
-----------------------------------------------

The reference system released no unsupported challenges. Disabling citation checking or scope checking separately released 36 unsupported claims each. Removing the conflict test released 18, removing the critic released 54 and forcing a decision released 180. The additional context-only removal released 18. Removing context and conflict together released 36. Components interact, so these differences cannot be added to estimate total effect.

The neural model receives sentences stripped of route and capture identity. In 18 unrelated-conflict and 18 reordered examples, an opposite value belongs to another route. The language replay sees opposing statements and returns conflicting context. The hybrid can only veto a structured support. It withheld all 36 and removed no additional unsupported approvals. These results support retaining the structured default.

A 2,000-draw cluster bootstrap resamples entire controls or entire templates separately. Neural unsupported acceptance ranges from 42.86% to 44.05% by control and 18.65% to 67.86% by template. Hybrid recall is 50% for each control but ranges from 0% to 100% when resampling the four positive templates. Degenerate intervals describe these fixtures. They cannot justify perfect generalization.

In ordinary release testing the old extraction pipeline had 2/60 incorrect releases. With the revised extractor both release-all and verification made 0/60 errors and retained every eligible statement. No pair differed. This does not estimate a benefit from verification. A sample containing ordinary developer mistakes and mismatched evidence is needed.

All 45 authored comparison policies matched. The engine identified all eight comparable repairs and made no false improvement among 36 non-repairs. It missed the ninth physical improvement when the migration changed origin. This is a deliberate trade-off between comparability and automatic credit for real changes.

On eight earlier reserved synthetic cases the original exact fault result was 7/8. The later 8/8 result reused those examples and is a development replay. Twelve separately authored boundary cases produced 12/12 correct values, judgments and fault sets. None supplies an independent field label.

09  Model confidence and runtime sensitivity
---------------------------------------------

The neural component integrates cross-encoder/nli-deberta-v3-xsmall through ONNX Runtime [6]. It has pretrained parameters. This project contributes the interface, evidence policy and experiments. No new network, training dataset or fine-tuning result is claimed.

On six development examples, non-neutral complete predictions at thresholds 0.70, 0.80, 0.90 and 0.95 produced two errors in four decisions, then one in three at each remaining threshold. None met a zero-development-error rule with positive coverage. Abstaining on all test inputs gives no accuracy estimate. The historical 0.70 threshold made eight decisions on 12 test examples and erred twice.

For top-class confidence p and correctness y, the binary Brier score averages (p - y) squared. Expected calibration error weights the absolute gap between mean confidence and accuracy in each of five equal-width bins by its sample share. Development scores were 0.319 and 0.362. Test scores were 0.222 and 0.246. Six and twelve observations cannot support a stable calibrator.

Case 240 pairs a cookie claim with a passage about HTTP resource references. A mismatched citation already requires withholding. Both platforms assign the highest score to contradiction, but the uncalibrated threshold changes whether that class becomes a decision.

| CPU runtime | Graph optimization disabled | Default optimization |
|---|---:|---:|
| Native macOS ARM | 0.715583 | 0.834193 |
| Docker Linux ARM | 0.715583 | 0.697167 |

Both platforms used ONNX Runtime 1.32.0, the same model digest and identical input tensor digests. Each cell was tested with one and two intra-operation threads and five repeats per setting. Results were stable at six decimal places. Disabling optimization removed the observed gap. This isolates a configuration dependency without identifying the responsible numerical kernel. Both hybrid outcomes withheld the claim. The production threshold and optimizer remain unchanged.

10  Performance and verification
--------------------------------

The timing experiment used an Apple M5 with ten logical cores, arm64 macOS 27.2.1, Python 3.12.16, NumPy 2.5.5, tokenizers 0.23.3 and ONNX Runtime 1.32.0. Five calls warmed each path. Timed serial repetitions used a monotonic clock. The baseline is commit 0319755 with the same timing harness.

| Operation | Calls | p50 before / after ms | p95 after ms | p99 after ms |
|---|---:|---:|---:|---:|
| Repeated lookup | 3,000 | 0.05492 / 0.00079 | 0.00088 | 0.00108 |
| Atlas assessment | 500 | 1.17142 / 0.56079 | 0.59383 | 0.61475 |
| Neural replay | 120 | 4.20812 / 4.22860 | 4.27679 | 4.29621 |

Atlas throughput rose from 850 to 1,775 calls per second. The revised process peak grew from about 33 MiB after Atlas to 527 MiB after neural replay. CPU use during model replay was about 199% of one core. A warm lookup favors repeated vocabulary. These are measurements in a single process. Network latency, concurrent throughput and cross-device stability remain untested by this timing harness.

The local verification suite passed 109 Python and six JavaScript tests, the loopback comparison and ten reference CSV comparisons. Instrumented native tests covered 2,189 of 2,686 statements and 596 of 804 branches across the application and three review scripts. The measured Halluscope module covered 114/117 statements and 56/58 branches. Coverage records execution and cannot establish correctness.

The guided example passed a manual Safari baseline, update, missing-page and restart walkthrough. WebKit tested keyboard navigation and layouts at 375, 768 and 1,440 pixels. Thirteen automated accessibility checks passed using axe-core 4.10.3. Human success, screen reader usability and completion times remain unmeasured.

11  Independent evaluation and ethics
--------------------------------------

The planned external wave uses five or more independently developed applications with distinct owners and families. Written permission, an agreed release window and a separate development exclusion roster precede enrollment. A coordinator verifies aliases, common ancestry and redaction. The private intake rejects overlapping codes, duplicate consent digests, missing confirmations and exact duplicate evidence cases. Code cannot prove truthful declarations.

Use consecutive natural claims and keep deliberate changes in a separate stratum. Two independent reviewers label anonymized cases before seeing model output or each other's answers. Preserve original ratings. Compute raw agreement and Cohen's kappa, defined as (observed - chance) / (1 - chance) using marginal probabilities. If chance agreement is one, report kappa as undefined. A separate adjudicator resolves disputes with recorded reasons before scoring.

For the same eligible natural claims, compare approval of every determinate claim with the structured gate. Count incorrect releases prevented and correct releases lost. Resample whole applications with replacement, preserving paired outcomes. A proposed success criterion is a positive lower 95% bound for prevented errors per eligible claim with at least 95% observed retention of correct claims. Five applications are an initial feasibility target. Plan a separate confirmatory sample with an independent pilot.

For usability, give each consenting new user an unprimed local account. Alternate the order of the repaired and missing-page releases. Record completion, accuracy, elapsed time, prompts and misinterpretations. Include keyboard-only and regular VoiceOver participants where possible. Retain incomplete tasks and separate retests. The guided tutorial must stay out of the initial assessment.

Do not collect credentials or private response bodies. Use the least excerpt needed, redact twice, separate the identity key and receipts, agree on deletion and withdrawal arrangements, and publish only permitted aggregates after checking small groups. No owner, reviewer or participant was recruited in this work. The software rehearsal uses fabricated fixtures solely to exercise the commands. It provides no empirical human result.

12  Limitations, contribution and references
--------------------------------------------

The strongest result is an operational distinction between evidence that supports a response claim and evidence that supports a change across releases. The project combines typed evidence, ordered judgments with multiple recorded reasons, a comparison policy and a replayable study. The failure cases show why checking the citation alone is inadequate and why a language veto can suppress valid statements.

Authored labels may encode the same assumptions as the verifier. Templates and repeated controls induce dependence. Small confidence samples, one test machine, single-process scheduling, version-sensitive inference and limited passive observations constrain interpretation. Future work should prioritize the independent wave, then test context-preserving language representations on new development applications. A new held-out cohort is required before changing release policy.

Individual contribution and assistance

The student identified the final-year project and requested this evaluation. The history supplied does not establish individual authorship of each implementation. Earlier project notes disclose AI assistance with the implementation and authored labels. This revision used it for software changes, tests, analysis and writing. The student's independent work must be substantiated by dated evidence and a live explanation. The contribution register separates project artifacts, external work and unresolved attribution.

References

1. Thorne et al. (2018). [FEVER, a large-scale dataset for fact extraction and verification](https://aclanthology.org/N18-1074/). NAACL.
2. Min et al. (2023). [FActScore, fine-grained atomic evaluation of factual precision](https://aclanthology.org/2023.emnlp-main.741/). EMNLP.
3. Es et al. (2024). [RAGAS, automated evaluation of retrieval augmented generation](https://aclanthology.org/2024.eacl-demo.16/). EACL Demonstrations.
4. Geifman and El-Yaniv (2017). [Selective Classification for Deep Neural Networks](https://papers.nips.cc/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html). NeurIPS.
5. Guo et al. (2017). [On Calibration of Modern Neural Networks](https://proceedings.mlr.press/v70/guo17a.html). ICML.
6. [Pretrained cross-encoder model card](https://huggingface.co/cross-encoder/nli-deberta-v3-xsmall). Revision a150876415327c80daeff35ca6f68f5ed8cf5c24.

Reproduction files include scripts/verify_all.sh, scripts/review_study.py, benchmarks/review-v3, BENCHMARK_RESULTS.md, docs/SOURCES.md and RESEARCH_VALIDATION.md. The root contribution register and pending tasks record outstanding evidence.
