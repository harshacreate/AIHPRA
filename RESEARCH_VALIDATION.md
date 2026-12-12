Research validation
===================

Evidence boundary
-----------------

The public archive contains authored tests and replays. No independent applications, human labels or usability sessions were supplied for this edition. A five-application simulation checks the workflow only. Keep private records outside this project. Use the [field guide](docs/FIELD-GUIDE.md) with the [owner record](research/assessment/consent-template.md), [intake specification](research/assessment/intake.md), [reviewer guide](research/assessment/reviewer-guide.md) and [usability guide](research/assessment/usability.md).

| Question | Prediction and decision rule | Evidence so far |
|---|---|---|
| Does verification prevent incorrect ordinary releases? | Fewer incorrect releases per eligible claim on identical natural inputs. Require a positive lower 95% application interval for the decrease and at least 95% observed retention of correct eligible claims. Report losses separately. | The archive has no errors to prevent. The external test is pending. |
| Does the neural veto help? | Require fewer unsupported approvals than the structured gate without losing more than 5 percentage points of support recall. | No benefit on the authored challenge. Recall falls by 50 points. |
| Does context matter? | Disable each prerequisite and count newly accepted unsupported claims. | Removing context alone allows 18 additional releases. |
| Does a missing page count as improvement? | Zero false improvements, identify every comparable repair. Also count actual repairs hidden by the policy. | 0/36 false improvements, 8/8 comparable repairs, one cross-origin repair missed. |
| Can new users explain the result? | Record unaided correct completion of both comparisons per participant, time, prompts and wrong decisions. Target five of six correct pairs and no mistaken 404 repair. | No observations. Keyboard automation is a functional test. |

These are proposed criteria for the next study. Historical results were already known when they were written. Agree them with the supervisor and time-stamp the protocol, build ID, window, stopping rule and exclusion key before enrollment. Treat the first five families as a feasibility wave. Use a separate pilot to estimate discordance and within-app dependence before fixing the size of a confirmatory wave. Do not extend collection in response to interim accuracy.

Paired design
-------------

1. Use one independently developed application from each of at least five unrelated owners and families. Check shared starter code, forks, aliases and prior use with each owner. Freeze the development list, then run the external preparation command. Hold every enrolled app out. A checksum proves neither identity nor permission.
2. Accept only authorized, already redacted material. Take consecutive eligible release claims within the frozen window, including difficult ones. Aim for four ordinary claims and two separate alterations per app. Require one ordinary claim at minimum. Record shortfalls and exclusions. Never turn an authored alteration into an ordinary claim.
3. Both reviewers work privately before model output. Seal their original sheets, record raw agreement and Cohen's kappa by dimension, then send disputes to a third person. Retain reasons and unresolved evidence. For optional parser replay, freeze the response labels separately before predictions. Separate extraction from verification errors.
4. Compare release-all and the structured decision on the same original present or missing candidates. Keep unknowns as ineligible and report their count. For each eligible item, the benefit is one if an incorrect release was blocked, otherwise zero. The cost is one if a correct release was blocked. Show both counts, their eligible denominators, bad releases divided by releases and per-app results. If no errors exist in the input, report that the gate had no opportunity to reduce them.
5. Sample whole applications with replacement 2,000 times, retaining all paired rows together. Report ratio-of-sums percentile bounds, eligible application counts and the raw table. Fewer than two contributing applications yields no interval. Do not treat a constant zero bootstrap distribution as proof of zero risk. Five clusters cannot establish population performance. Withhold conclusions if eligibility, representation or independent review is inadequate.

Agreement uses the observed match fraction and the expected match fraction from reviewer marginals. Kappa equals their difference divided by one minus expected agreement. Constant marginals can make it undefined. Compute agreement before adjudication and never replace initial responses with the consensus. The interval in the external report covers initial release agreement, not kappa. The synthetic study uses separate one-way resampling by control and by template. These are sensitivity checks for crossed dependence.

Reproduction
------------

Run `sh scripts/verify_all.sh` with Docker, recent Node.js and Python 3.12 available. The first build requires network access. For the offline study start the normal local stack separately as described in the field guide. The private wrapper rejects a study folder inside the project and runs without networking. Record consent and review approvals before populating any records.

The original evaluator archive, split files, model and previous predictions remain unchanged. The [diagnostic script](scripts/review_study.py) compares the current runtime to the archive and emits separate ablations, reliability measures and a case 240 probe. It makes no production threshold or model changes. See [results](BENCHMARK_RESULTS.md) and the [report](docs/FINAL_REPORT.md).
