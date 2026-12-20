# Literature review

Scope: evidence attribution, selective decisions, calibration and web-policy measurement. This is an abstract-level scoping review with selected proceedings metadata checks, not a systematic review. Limitations and proposed applications below are our interpretation. Full-text review is still required before submission.

Bibliography keys correspond to `references.bib`. Sources were identified through public proceedings and OpenAlex metadata. No numerical results are transferred to AIHPRA.

## [FEVER: a Large-scale Dataset for Fact Extraction and VERification](https://doi.org/10.18653/v1/n18-1074)

**paper00** · James Thorne, Andreas Vlachos, Christos Christodoulopoulos, Arpit Mittal · 2018 · Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (NAACL-HLT)

- **Problem** Verify textual claims against Wikipedia.
- **Method** Annotators label altered claims and identify supporting or refuting sentences. A retrieval-and-verification baseline is evaluated.
- **Contribution** Separates verdicts from evidence selection.
- **Limitation** Wikipedia sentences differ from runtime observations.
- **AIHPRA relevance** Use evidence IDs as well as verdicts.
- **Opportunity** Test whether a verdict changes when its citation is swapped.

## [Fact or Fiction: Verifying Scientific Claims](https://doi.org/10.18653/v1/2020.emnlp-main.609)

**paper01** · David Wadden, Shanchuan Lin, Kyle Lo, Lucy Lu Wang, Madeleine van Zuylen, Arman Cohan, Hannaneh Hajishirzi · 2020 · Conference on Empirical Methods in Natural Language Processing (EMNLP)

- **Problem** Check scientific claims against literature.
- **Method** Experts write claims and annotate abstract rationales for a retrieval and classification pipeline.
- **Contribution** Introduces a domain-specific evidence benchmark.
- **Limitation** Abstracts cannot represent every full-text qualification.
- **AIHPRA relevance** Domain expertise matters for labels.
- **Opportunity** Ask independent reviewers to label real release evidence.

## [Get Your Vitamin C! Robust Fact Verification with Contrastive Evidence](https://doi.org/10.18653/v1/2021.naacl-main.52)

**paper02** · Tal Schuster, Adam Fisch, Regina Barzilay · 2021 · Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (NAACL-HLT)

- **Problem** Measure sensitivity to small factual revisions.
- **Method** Pairs claims with closely related evidence revisions.
- **Contribution** Contrastive cases expose brittle verification.
- **Limitation** Text edits need not resemble operational changes.
- **AIHPRA relevance** A changed capture can invalidate a previous decision.
- **Opportunity** Pair same-value cases across changed scopes.

## [FEVEROUS: Fact Extraction and VERification Over Unstructured and Structured information](https://datasets-benchmarks-proceedings.neurips.cc/paper/2021/file/68d30a9594728bc39aa24be94b319d21-Paper-round1.pdf)

**paper03** · Rami Aly, Zhijiang Guo, Michael Sejr Schlichtkrull, James Thorne, Andreas Vlachos, Christos Christodoulopoulos, Oana Cocarascu, Arpit Mittal · 2021 · NeurIPS Datasets and Benchmarks

- **Problem** Verify claims using tables and text.
- **Method** Annotates evidence from both representations and evaluates a baseline.
- **Contribution** Requires reasoning over structured and unstructured evidence.
- **Limitation** Wikipedia provenance differs from application capture provenance.
- **AIHPRA relevance** Typed observations can complement prose.
- **Opportunity** Compare structured and text-only decisions on matched inputs.

## [Enabling Large Language Models to Generate Text with Citations](https://doi.org/10.18653/v1/2023.emnlp-main.398)

**paper04** · Tianyu Gao, Howard H Yen, Jiatong Yu, Danqi Chen · 2023 · Conference on Empirical Methods in Natural Language Processing (EMNLP)

- **Problem** Evaluate generated answers with citations.
- **Method** Builds retrieval corpora and assesses answer correctness and citation quality.
- **Contribution** Makes citation completeness independently measurable.
- **Limitation** Automatic citation scoring is not a runtime guarantee.
- **AIHPRA relevance** A plausible answer can cite the wrong observation.
- **Opportunity** Measure citation validity separately from claim truth.

## [RAGAs: Automated Evaluation of Retrieval Augmented Generation](https://doi.org/10.18653/v1/2024.eacl-demo.16)

**paper05** · Shahul Es, Jithin James, Luis Espinosa-Anke, Steven Schockaert · 2024 · Conference of the European Chapter of the Association for Computational Linguistics

- **Problem** Evaluate retrieval-augmented answers without reference answers.
- **Method** Uses model-based measures of faithfulness and relevance.
- **Contribution** Offers a practical reference-light evaluation framework.
- **Limitation** Model judgments can inherit model errors.
- **AIHPRA relevance** Useful comparison for text projections.
- **Opportunity** Check agreement with typed evidence rather than accepting the score alone.

## [ARES: An Automated Evaluation Framework for Retrieval-Augmented Generation Systems](https://doi.org/10.18653/v1/2024.naacl-long.20)

**paper06** · Jon Saad-Falcon, Omar Khattab, Christopher Potts, Matei Zaharia · 2024 · Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (NAACL-HLT)

- **Problem** Estimate retrieval and answer quality with limited labels.
- **Method** Combines synthetic training data with a small human-labeled set for statistical evaluation.
- **Contribution** Uses prediction-powered inference to estimate aggregate quality.
- **Limitation** Requires representative labeled examples and assumptions.
- **AIHPRA relevance** Human labels are needed for external validation.
- **Opportunity** Estimate uncertainty from independently reviewed applications.

## [Evaluating the Factual Consistency of Abstractive Text Summarization](https://doi.org/10.18653/v1/2020.emnlp-main.750)

**paper07** · Wojciech Kryściński, Bryan McCann, Caiming Xiong, Richard Socher · 2020 · Conference on Empirical Methods in Natural Language Processing (EMNLP)

- **Problem** Identify inconsistent summaries.
- **Method** Trains on synthetic factual perturbations and evaluates annotated summaries.
- **Contribution** Provides a lightweight factual consistency classifier and evidence spans.
- **Limitation** Synthetic perturbations can introduce artifacts.
- **AIHPRA relevance** Generated release claims may differ from authored examples.
- **Opportunity** Hold out change templates and obtain natural claims.

## [TRUE: Re-evaluating Factual Consistency Evaluation](https://doi.org/10.18653/v1/2022.naacl-main.287)

**paper08** · Or Honovich, Roee Aharoni, Jonathan Herzig, Hagai Taitelbaum, Doron Kukliansy, Vered Cohen, Thomas Scialom, Idan Szpektor, Avinatan Hassidim, Yossi Matias · 2022 · Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (NAACL-HLT)

- **Problem** Compare factual consistency metrics across tasks.
- **Method** Standardizes human-annotated examples and evaluates metrics at example level.
- **Contribution** Shows why system-level correlations can conceal individual errors.
- **Limitation** Task and annotation differences remain.
- **AIHPRA relevance** Evaluate individual release decisions, not only averages.
- **Opportunity** Report error types and per-family performance.

## [SummaC: Re-Visiting NLI-based Models for Inconsistency Detection in Summarization](https://doi.org/10.1162/tacl_a_00453)

**paper09** · Philippe Laban, Tobias Schnabel, Paul N. Bennett, Marti A. Hearst · 2022 · Transactions of the Association for Computational Linguistics

- **Problem** Apply inference models to long summaries.
- **Method** Segments documents and aggregates sentence-pair inference scores.
- **Contribution** Addresses a granularity mismatch in consistency checking.
- **Limitation** Sentence segmentation can omit cross-sentence context.
- **AIHPRA relevance** Typed scope can be lost in sentence projection.
- **Opportunity** Measure how scope loss changes a verifier decision.

## [FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation](https://doi.org/10.18653/v1/2023.emnlp-main.741)

**paper10** · Sewon Min, Kalpesh Krishna, Xinxi Lyu, Mike Lewis, Wen-tau Yih, Pang Wei Koh, Mohit Iyyer, Luke S. Zettlemoyer, Hannaneh Hajishirzi · 2023 · Conference on Empirical Methods in Natural Language Processing (EMNLP)

- **Problem** Evaluate mixed-quality long-form outputs.
- **Method** Decomposes text into atomic facts and checks them against a knowledge source.
- **Contribution** Reports factual precision at a finer granularity.
- **Limitation** Atomic decomposition and source quality influence estimates.
- **AIHPRA relevance** Release reports contain multiple independent claims.
- **Opportunity** Report each claim and its evidence separately.

## [Evaluating Evidence Attribution in Generated Fact Checking Explanations](https://doi.org/10.18653/v1/2025.naacl-long.282)

**paper11** · Rui Xing, Timothy Baldwin, Jey Han Lau · 2025 · Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (NAACL-HLT)

- **Problem** Evaluate attribution in fact-checking explanations.
- **Method** Masks citations and evaluates recovery with human and automated annotators.
- **Contribution** Separates explanation attribution from verdict quality.
- **Limitation** Recovery is an indirect measure and depends on curated evidence.
- **AIHPRA relevance** Supports testing citation-to-observation links.
- **Opportunity** Compare exact links with masked-citation recovery.

## [Provenance: A Light-weight Fact-checker for Retrieval Augmented LLM Generation Output](https://doi.org/10.18653/v1/2024.emnlp-industry.97)

**paper12** · Hithesh Sankararaman, Mohammed Nasheed Yasin, Tanner Sorensen, Alessandro Di Bari, Andreas Stolcke · 2024 · Conference on Empirical Methods in Natural Language Processing (EMNLP)

- **Problem** Check generated outputs against retrieved context.
- **Method** Uses compact inference models to score context-output pairs.
- **Contribution** Provides a low-cost text-level factuality signal.
- **Limitation** Text scores cannot establish capture identity.
- **AIHPRA relevance** Relevant to the existing optional language verifier.
- **Opportunity** Test typed identity checks before text scoring.

## [Selective Classification for Deep Neural Networks](https://proceedings.neurips.cc/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html)

**paper13** · Yonatan Geifman, Ran El‐Yaniv · 2017 · NeurIPS

- **Problem** Allow a classifier to reject uncertain cases.
- **Method** Uses confidence thresholds to trade decisions for coverage.
- **Contribution** Makes selective risk explicit.
- **Limitation** Thresholds depend on calibration and data distribution.
- **AIHPRA relevance** Abstention is a first-class result.
- **Opportunity** Plot coverage against decision error.

## [SelectiveNet: A Deep Neural Network with an Integrated Reject Option](https://proceedings.mlr.press/v97/geifman19a.html)

**paper14** · Yonatan Geifman, Ran El‐Yaniv · 2019 · ICML

- **Problem** Learn prediction and rejection jointly.
- **Method** Trains a network with a selection head and coverage objective.
- **Contribution** Integrates rejection into model training.
- **Limitation** A learned selector needs representative training data.
- **AIHPRA relevance** Shows an alternative to a fixed threshold.
- **Opportunity** Compare learned selection only after collecting independent labels.

## [Selective Classification via One-Sided Prediction](https://proceedings.mlr.press/v130/gangrade21a.html)

**paper15** · Aditya Gangrade, Anil Kag, Venkatesh Saligrama · 2021 · AISTATS

- **Problem** Control errors in selective classification.
- **Method** Optimizes class-specific one-sided prediction regions.
- **Contribution** Targets high-accuracy selective decisions.
- **Limitation** Its assumptions differ from dependent synthetic evidence.
- **AIHPRA relevance** Motivates reporting errors alongside coverage.
- **Opportunity** Evaluate asymmetric costs for false support.

## [On Calibration of Modern Neural Networks](https://proceedings.mlr.press/v70/guo17a.html)

**paper16** · Chuan Guo, Geoff Pleiss, Yu Sun, Kilian Q. Weinberger · 2017 · ICML

- **Problem** Assess whether confidence reflects correctness.
- **Method** Studies calibration and compares post-hoc scaling methods.
- **Contribution** Demonstrates calibration can differ from accuracy.
- **Limitation** In-distribution calibration need not survive shift.
- **AIHPRA relevance** A posterior score is not a guarantee.
- **Opportunity** Report calibration by application family.

## [Can You Trust Your Model's Uncertainty? Evaluating Predictive Uncertainty Under Dataset Shift](https://papers.neurips.cc/paper_files/paper/2019/file/8558cb408c1d76621371888657d2eb1d-Paper.pdf)

**paper17** · Yaniv Ovadia, Emily Fertig, Jie Ren, Zachary Nado, D. Sculley, Sebastian Nowozin, Joshua V. Dillon, Balaji Lakshminarayanan, Jasper Snoek · 2019 · NeurIPS

- **Problem** Measure uncertainty under distribution shift.
- **Method** Benchmarks uncertainty methods under changed data distributions.
- **Contribution** Shows uncertainty quality can degrade under shift.
- **Limitation** Benchmark shifts do not cover every deployment shift.
- **AIHPRA relevance** Synthetic families share a generator.
- **Opportunity** Evaluate new organizations and collection conditions.

## [Conformal Risk Control](https://proceedings.iclr.cc/paper_files/paper/2024/hash/f3549ef9b5ff520a7e41ff3cc306ab2b-Abstract-Conference.html)

**paper18** · Anastasios Nikolas Angelopoulos, Stephen Bates, Adam Fisch, Lihua Lei, Tal Schuster · 2024 · ICLR

- **Problem** Control expected monotone loss.
- **Method** Develops a calibration procedure for bounded monotone losses.
- **Contribution** Extends conformal prediction to broader risk objectives.
- **Limitation** Validity depends on exchangeability and monotonicity.
- **AIHPRA relevance** Clarifies why this heuristic has no formal risk guarantee.
- **Opportunity** Investigate a compatible loss on independent calibration data.

## [The Security Lottery: Measuring Client-Side Web Security Inconsistencies](https://www.usenix.org/conference/usenixsecurity22/presentation/roth)

**paper19** · Sebastian Roth, Stefano Calzavara, Moritz Wilhelm, Alvise Rabitti, Ben Stock · 2022 · USENIX Security

- **Problem** Measure inconsistent client-side policies.
- **Method** Compares policy behavior across client characteristics.
- **Contribution** Demonstrates that one observation may not represent all clients.
- **Limitation** Measurements describe the sampled sites and configurations.
- **AIHPRA relevance** Scope claims to the captured context.
- **Opportunity** Avoid inferring site-wide properties from one response.

## [Reining in the Web's Inconsistencies with Site Policy](https://doi.org/10.14722/ndss.2021.23091)

**paper20** · Stefano Calzavara, Tobias Urban, Dennis Tatang, Marius Steffens, Ben Stock · 2021 · NDSS

- **Problem** Address inconsistent policies across a site.
- **Method** Analyzes inconsistencies and proposes a site-policy mechanism.
- **Contribution** Connects inconsistent observations to a policy-level design.
- **Limitation** Deployment and compatibility affect applicability.
- **AIHPRA relevance** Distinguishes observed response from intended policy.
- **Opportunity** Represent policy declarations separately from observations.

## [Head(er)s Up! Detecting Security Header Inconsistencies in Browsers](https://doi.org/10.1145/3719027.3765119)

**paper21** · Jannis Rautenstrauch, Tuan Thanh NGUYEN, Karthik Ramakrishnan, Ben Stock · 2025 · ACM CCS

- **Problem** Study browser differences in security-header handling.
- **Method** Examines header processing across browsers.
- **Contribution** Highlights that interpretation can vary with implementation.
- **Limitation** Browser-specific behavior limits generalization.
- **AIHPRA relevance** Record interpretation context in evidence.
- **Opportunity** Add independently verified browser metadata.

## [Know What You Don’t Know: Unanswerable Questions for SQuAD](https://doi.org/10.18653/v1/p18-2124)

**paper24** · Pranav Rajpurkar, Robin Jia, Percy Liang · 2018 · Proceedings of the conference - Association for Computational Linguistics. Meeting

- **Problem** Recognize when a question lacks an answer in context.
- **Method** Adds unanswerable questions to a reading-comprehension benchmark.
- **Contribution** Tests the ability to abstain instead of guessing.
- **Limitation** Textual questions differ from operational evidence.
- **AIHPRA relevance** Missing capture data should not become a negative observation.
- **Opportunity** Include deliberately incomplete observations.

## [Selective Question Answering under Domain Shift](https://doi.org/10.18653/v1/2020.acl-main.503)

**paper25** · Amita Kamath, Robin Jia, Percy Liang · 2020 · Proceedings of the conference - Association for Computational Linguistics. Meeting

- **Problem** Abstain when question-answering data shifts.
- **Method** Evaluates selective answering under domain shift.
- **Contribution** Studies confidence-based rejection beyond the training distribution.
- **Limitation** QA results do not directly transfer to security evidence.
- **AIHPRA relevance** Family holdouts test a limited form of shift.
- **Opportunity** Compare external application families with synthetic splits.
