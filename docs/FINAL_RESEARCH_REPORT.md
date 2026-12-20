# Final research report

## Outcome

The existing AIHPRA Security Assurance Studio remains the product. Its original documented purpose is checking web security claims against captured observations and comparing releases. The research extension is an offline study of selecting scoped evidence under a budget. It does not change the live assessment policy.

## Before and after

| Dimension | Before | After |
|---|---|---|
| Research | Authored structured and language challenges | A separate grouped synthetic study with explicit hypotheses and costs |
| Evaluation | Historical challenge and ordinary release results | Trained static and categorical naive Bayes comparisons, ablation, sensitivity and family bootstrap |
| Reproducibility | Existing scripts and snapshots | Seeded generator, disjoint splits, hashes, quality report and frozen outputs |
| Interface | Existing assurance and comparison studio | Read-only research dashboard with matrices and example traces |
| Access control | Owner-scoped authenticated workspace | Analyst and read-only reviewer roles with a forward migration and role-change record |
| Communication | Existing reports and presentation | Manuscript draft, portfolio material, defense guide and demonstration scripts |

## Measured result

On 200 synthetic test cases from five families, the adaptive policy covered 94.0 percent with one wrong decision and mean loss 0.2296. The trained static order covered 98.5 percent with zero wrong decisions and mean loss 0.1242. Categorical naive Bayes matched the static result on this test. The naive Bayes comparison was added after the initial test was inspected.

The adaptive minus static loss difference was 0.10535. A descriptive bootstrap over five families gave an interval from 0.0157 to 0.25825. Repeated splits sometimes reversed the ranking and reuse the same data. The no-regime adaptive ablation achieved 96.0 percent coverage and zero wrong decisions on the primary split.

The work demonstrates an implemented and reproducible application-specific method. The pilot does not establish novelty over the literature, external effectiveness or a publication-ready scientific claim.

## Verification

The local Compose stack built and reached healthy status on Apple Silicon. All 129 Python tests passed in the final container, and all six JavaScript tests passed locally. The research dashboard was checked in WebKit, including matrix, sensitivity, theme and example behavior. The dataset regenerated exactly and the experiment outputs, chart and Python SBOM matched the frozen artifacts. The IEEE-style draft compiled with Tectonic and BibTeX. The TeX engine reported font substitution and line-fitting warnings.

See REPRODUCIBILITY.md and docs/DEVSECOPS.md for commands and scope. GitHub Actions reports hosted CI status. Independent field study and external security assessment remain outstanding.

## Limitations and next work

The source costs and reliability are synthetic assumptions. Five test families provide limited evidence. The policy scores are heuristics. A future study needs authorized independent captures, blinded labels, agreement measurement, preregistration and a fresh application-held-out test cohort.

The literature review is abstract-level and needs full-text verification. No third-party implementation was incorporated into the new study. Rights for inherited assets, the proposed license and authorship require review. The manuscript is an unsubmitted draft.

The original local project was preserved. The source, synthetic data and draft materials are maintained together in this repository. No separate preprint submission, dataset deposit or paid service is part of this release.
