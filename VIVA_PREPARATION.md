AIHPRA viva preparation
=======================

Use the [six-minute script](docs/VIVA.md), [presentation](docs/Presentation.pdf), [contribution summary](docs/Contribution.pdf) and [report](docs/FINAL_REPORT.md). The literature comparison is in report section 02. The complete method comparison is in [benchmark results](BENCHMARK_RESULTS.md). Explain the evidence in your own words.

Technical walkthrough
---------------------

1. Open the Atlas example. In aihpra/web.py follow atlas_demo to atlas_steps. The route returns selected facts from fixed fixtures. It has no URL input. Contrast this with the account-bound workspace and session checks in accounts.py.
2. Open workspace.demo and assess.demo_capture. Follow the original, repaired and unavailable variants. Identify the status, media, headers, body and stable route. Explain why changing the status and content type affects comparability.
3. In assess.py follow assess through policy and the other fact extractors. Pick the CSP result. Distinguish the statement that a header was absent from the recommendation to improve a policy. Follow the fact into the trace.
4. In halluscope.py inspect TOKENS, WEIGHTS, retrieve and rank_guidance. Explain the length factor, term saturation, stable tie order and cache. Then trace diagnose and audit. Identify which facts are necessary, which are contextual and which only explain a rule.
5. In assurance.enrich find the capture, observation, finding, claim, judgment and proposal. Follow the cites and verifies edges. Explain why the manifest includes version information. In snapshot, trace validation before baseline promotion. In compare, follow incompatible context before checking status changes.
6. In selection.py run through sentence, language_input, neural_judgment and combine. Underline the missing route and capture fields. In replay.py trace model loading, pair encoding, score normalization, truncation and the threshold. Reproduce case 240 in scripts/review_study.py.
7. In workspace.submit follow the capacity reservation, immediate transaction, job record and pool handoff. Explain the two admission failure paths, the finally block and recover. Trace the owner filter on retrieval. Explain what a restart destroys.
8. In scripts/independent_review.py trace prospective_split, prepare, seal, reconcile, score and paired_intervals. In scripts/fieldwork.py inspect parser replay, usability and field_report. Identify exactly what a human must attest and what is mechanically checked.

Learning checklist
------------------

| Explain without notes | Demonstrate locally |
|---|---|
| Response scope, bounded collection and redaction | Identify what a partial capture cannot establish. |
| Control extraction, typed values and applicability | Predict all three Atlas CSP outcomes. |
| BM25 terms, inverse frequency, length and caching | Calculate a small ranking by hand and explain a tie. |
| Atomic claims, citations, counterevidence and judgment precedence | Trace one multi-fault example and identify the primary reason. |
| Graph identity, keyed routes, digests and schema compatibility | Follow a claim to its observation and explain integrity limits. |
| Baseline promotion, state transitions and incomparable contexts | Explain why a migration requires a new baseline. |
| Tokenization, logits, softmax, confidence, truncation and abstention | Explain the platform probe and why the model stays optional. |
| Session binding, ownership, retention, transactions and job recovery | Reproduce the simulated worker failure. |
| Confusion matrix, precision, recall, macro F1 and coverage | Recompute one method from its rows. |
| Cluster sampling, pairing, kappa, calibration and study leakage | Explain why 324 cases are not 324 independent users. |
| Docker isolation, checksums, frozen replay, CI and accessibility | Run the verification command and explain each stage. |
| Consent, provenance, third-party work and individual contributions | Produce dated evidence and disclose help accurately. |

Independent practice
--------------------

Work in a disposable local copy. Write a failing test before each change. Keep the archived datasets and production defaults untouched.

1. Add a new fixture with an incompatible media context. Predict the outcome, implement the test and explain the result from compare.
2. Add a second observation from another route and reverse row order. Then move it to the same route. Explain which judgment changes and why.
3. Implement an uncached ranking in a test. Compare IDs for repeated terms, unknown terms, ties and a zero limit. Measure cold and warm calls separately.
4. Add a mock database failure after queue insertion. Show how to release capacity exactly once. Confirm the error log contains neither target nor account data.
5. Design a separate development-only route-aware text representation. Test it on newly written pairs. Specify a fresh held-out evaluation before considering a policy change.
6. Hand-calculate a two-reviewer agreement table and resample applications rather than rows. Explain a zero-denominator result. Do not use practice ratings as field evidence.

Offline fallback
----------------

Build once with network access. Start the cached local services and open the guided example at http://127.0.0.1:8713/demo. If Docker is unavailable, open the presentation PDF locally. Use slides 2 and 16 to explain the baseline, update and missing route, slide 12 for case 240, and slide 14 for the ordinary release tie. Show [the saved comparison](docs/screenshots/release-comparison.png). Identify this as a recorded walkthrough.

Fifty probable questions
-------------------------

| No. | Question | Answer |
|---:|---|---|
| 1 | What problem does the project solve? | It checks whether the evidence supports a response claim and whether a later capture demonstrates a change. |
| 2 | Who uses it? | A developer or reviewer comparing authorized web application releases. |
| 3 | What is a response? | One server reply with status, headers and any captured body. |
| 4 | What is an observation? | A typed fact extracted from that reply under a named rule. |
| 5 | What is a claim? | A statement about one control and value in a defined context. |
| 6 | What is Halluscope? | The component that records evidence faults and decides whether to release a claim. |
| 7 | Why separate observation from guidance? | Guidance describes expectations. Only the captured observation can establish the measured value. |
| 8 | What does supported mean? | The specific statement passed the applicable checks, even if it describes a missing control. |
| 9 | What is a citation? | A reference to the observation offered as evidence. |
| 10 | Why require unique IDs? | A duplicated identifier makes it unclear which item the claim cites. |
| 11 | Why keep a route key? | It permits comparisons of the same location without displaying the raw path as the identity. |
| 12 | Why keep a capture ID? | The same route can produce different responses over time. |
| 13 | What is scope drift? | A statement extends beyond or differs from the measured context. |
| 14 | What is stale context? | The cited item belongs to a different capture. |
| 15 | What does unknown mean? | Available evidence cannot determine the value. |
| 16 | When is evidence conflicting? | Comparable usable observations disagree about a known value. |
| 17 | What is a contradiction? | A usable observation directly opposes the claim's known value. |
| 18 | Why record multiple faults? | Correcting one defect may leave other reasons to withhold. |
| 19 | Why use BM25? | It makes ranking a small local collection quick and inspectable. |
| 20 | What does inverse document frequency do? | It gives less weight to words that appear across many passages. |
| 21 | What is cached? | Normalized corpus terms and the corresponding ranking of document IDs. |
| 22 | How is a compound claim handled? | The explicit grammar splits supported AND clauses into separate atoms, up to eight. |
| 23 | What is NLI? | Natural language inference classifies the relation between a passage and a statement. |
| 24 | Which model is used? | The pretrained cross-encoder nli-deberta-v3-xsmall, executed locally through ONNX Runtime. |
| 25 | What is a logit? | A model output score before normalization. |
| 26 | How does softmax work? | Exponentiate the shifted logits and divide each by the sum of exponentials. |
| 27 | What does truncation change? | A shortened input can omit decisive evidence, so the affected inference is withheld. |
| 28 | How does the hybrid work? | It keeps a structured support only when the language check also supports it. |
| 29 | Why is the model optional? | It costs memory and time and lost useful claims in the measured challenge. |
| 30 | What is a release manifest? | A record separating approved statements from withheld evidence or claims. |
| 31 | What is a baseline? | A deliberately selected prior snapshot used for later comparisons. |
| 32 | What is an improvement? | Under compatible conditions an assessed review status becomes observed. |
| 33 | What is a regression? | A comparable observation changes from observed to requiring review. |
| 34 | What is persistent? | A review condition remains present across comparable captures. |
| 35 | Why is a 404 incomparable? | It does not provide the successful document needed to reassess the original condition. |
| 36 | What does a checksum establish? | Equality with a trusted recorded digest, subject to the hash's integrity assumptions. |
| 37 | Why SQLite? | It offers transactional local storage with a small deployment footprint. |
| 38 | Why an immediate transaction? | It serializes writers while checking the admission count and inserting the queued job. |
| 39 | What happens after restart? | Unfinished jobs from the prior boot become interrupted and ephemeral results may be gone. |
| 40 | Why bound concurrency? | It limits queued work and resource use during simultaneous requests. |
| 41 | What is precision? | Supported releases divided by all releases for the evaluated method. |
| 42 | What is support recall? | Supported claims retained divided by all supported reference claims. |
| 43 | What is macro F1? | The arithmetic mean of the five per-label F1 values. |
| 44 | What is decision coverage? | The share of inputs judged supported or contradicted. |
| 45 | Why report abstention? | A system can avoid errors by refusing to decide. |
| 46 | What does an ablation measure? | The observed change when a particular component is removed under fixed conditions. |
| 47 | What is inter-rater agreement? | The frequency with which independent reviewers assign the same label before resolution. |
| 48 | Why use Cohen's kappa? | It adjusts observed agreement for expected agreement from the reviewers' label frequencies. |
| 49 | What is p95 latency? | The time at or below which approximately 95% of measured calls finish. |
| 50 | What is the first next step? | Obtain protocol and recruitment approval, then freeze the independent evaluation before collecting evidence. |

Twenty difficult examiner questions
-----------------------------------

| No. | Question | Answer |
|---:|---|---|
| 1 | What is original here? | The project combines typed observation checks, reason-preserving decisions, comparable snapshots and reproducible failure experiments. Priority over all published systems is unproven. |
| 2 | Did you develop a new neural model? | No. The work integrates a pretrained model and tests whether a veto adds useful information. |
| 3 | Why keep a model that performed worse? | It provides a diagnostic comparison and a testable example of losing context. It does not control ordinary releases. |
| 4 | Can you explain every lost support? | In this replay, 18 unrelated-conflict and 18 reordered cases lose route identity. Each produces conflicting neural context. |
| 5 | Is case 240 a model error or a software error? | The top class is stable. The confidence crosses the threshold under different optimized runtimes. A wrong-control citation independently blocks release. |
| 6 | Did you identify the exact numerical cause? | No. Disabling graph optimization aligned the observed scores. Identifying a particular kernel needs finer controlled tracing. |
| 7 | Why not set the threshold to 0.69? | Choosing it after seeing case 240 would tune on evaluated data. A new rule needs separate development and confirmation. |
| 8 | Does zero test error prove calibration? | Zero decisions have no defined selective error rate. The historical default also made two errors in eight accepted test decisions. |
| 9 | Is a perfect structured score credible? | It is reproducible on authored patterns aligned with the rules. Transfer to independent claims is unmeasured. |
| 10 | Did the gate improve ordinary release accuracy? | Both arms released 60 correct claims. The old two-error pipeline also changed extraction, so it cannot isolate the gate's effect. |
| 11 | What if real developers rarely make these mistakes? | Count consecutive eligible claims and report the base rate. A low rate limits the achievable benefit and requires more independent applications. |
| 12 | Why not bootstrap individual claims? | Claims sharing a template or application are dependent. Resampling them separately can understate variation. |
| 13 | Are five applications sufficient? | They test feasibility. A confirmatory design needs expected error rates, dependence estimates and more independent clusters. |
| 14 | Can an owner disguise a related application? | Codes alone cannot prevent that. The coordinator must check ancestry, ownership and aliases before inclusion. |
| 15 | Can kappa be undefined with perfect agreement? | Yes. If both raters always use the same single label, chance agreement is one and the denominator is zero. |
| 16 | Does an evidence digest prove authenticity? | No. An untrusted party could recompute it. Provenance requires a trusted source or separately authenticated record. |
| 17 | Did the comparison miss a real fix? | Yes. One HTTP to HTTPS migration changed the origin. The policy withheld automatic credit and required a new baseline. |
| 18 | Is the retrieval speedup representative? | It measures warm repeated terms on one Mac. New vocabulary, cold starts, load and network time need different experiments. |
| 19 | Do passing accessibility checks prove usability? | No. They identify some technical issues. New users must still demonstrate successful, independent decisions with their usual tools. |
| 20 | What work can you personally claim? | State only the decisions and implementation you can substantiate. Show dated artifacts, disclose assistance and demonstrate an independent change. |
