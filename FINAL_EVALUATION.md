Final evaluation
================

Provisional evidence-based assessment, 13 December 2026

The proposed rubric is used because no applicable official department marking sheet was verified. These are review estimates for the available artifacts, not an institutional grade. The baseline is the project at 0319755 plus the earlier local submission materials. The requested 95 is a target. A target and an initial informal estimate provide no marking evidence.

| Category | Maximum | Before | Now | Basis and remaining limit |
|---|---:|---:|---:|---|
| Relevance and originality | 10 | 8 | 8 | Typed response evidence and release comparison solve a clear problem. Broad novelty is unproven. |
| Technical implementation | 15 | 12 | 14 | Worker and storage error paths now have regression tests. A supported header observation remains narrower than a full policy assessment. |
| Architecture and engineering | 10 | 8 | 9 | Bounded work, recovery, scoped state and separation of verification from inference. Process-local scheduling limits scale. |
| AI and machine learning | 10 | 5 | 7 | Model comparisons, loss analysis, calibration and controlled runtime probe. The pretrained veto has no demonstrated benefit here. |
| Research methodology | 15 | 11 | 13 | Added ablations, sensitivity to clustering and an external paired protocol. Small synthetic sets still dominate. |
| Independent experimental validation | 15 | 0 | 0 | No verified independent application labels or user observations. Protocol work is credited under methodology. |
| Testing and reproducibility | 10 | 8 | 9 | A single runner verifies the application and studies. Coverage is incomplete and runtime scores can vary. |
| Interface and demonstration | 5 | 3 | 4 | Guided local example, Safari and keyboard checks. User effectiveness is unmeasured. |
| Documentation and presentation | 5 | 3 | 5 | Technical report, editable slides, research evidence, timed script, contribution register and question bank. |
| Individual understanding and ownership | 5 | 0 | 0 | A personal defense, dated work samples and confirmation are pending. |
| Total | 100 | 58 | 69 | The 20 unverified marks are held open. Missing evidence is not a finding about the student's ability. |

The revised project earns 69 of the 80 points that can currently be assessed from artifacts. Awarding every open validation and ownership mark would bring this estimate to 89. Reaching 95 would also require evidence of stronger originality, technical depth, generalization or model utility. A negative result is valuable even when it does not justify adopting the model.

Verification record
-------------------

| Check | Observed outcome | Limit |
|---|---|---|
| Python tests | 109 passed natively and in the local Docker run. | Includes controlled failures and synthetic inputs. |
| JavaScript | 6 tests passed across editor, source mapping and charts. | No exhaustive browser coverage. |
| Coverage with branches | 2,189/2,686 statements, 596/804 branches, 79.8% combined. Halluscope 97%, comparison module 91%, workspace 82%, account module 80%, review study 93%. | Native Python tests only. Excludes UI and subprocess execution. |
| Local verification | Studio, configuration lab and local inbox healthy. Build validated the model checksum manifest. The isolated loopback check found the CSP improvement and nine incomparable controls after route loss. | Requires an initial image build. Base image tags can move. |
| Benchmark replay | Six reviewer, three distinction and one submission table matched the Docker references. Historical data and evaluator remain separate. | One neural-only decision changed on native macOS. |
| Independent workflow | Five synthetic app records passed the offline claim, parser and usability rehearsal. | No real participants or field outcomes. |
| Interface | Manual Safari walkthrough and restart passed. WebKit passed widths 375, 768 and 1440, keyboard and account flows. Thirteen axe-core 4.10.3 checks passed. | No manual assistive-technology study. |
| Distribution | A failing export test reproduced inclusion of unlisted private documents. The revised document list excludes those files and resets intake templates. | Always inspect the final manifest and obtain permission for any new source material. |

Reproduce with `sh scripts/verify_all.sh`. With the pinned Python dependencies and coverage 7.18.0, run the following commands for the native branch measurement in a clean environment.

    python -m coverage run --branch --source=aihpra,scripts.independent_review,scripts.fieldwork,scripts.review_study -m unittest discover -s tests
    python -m coverage report

The [audit](PROJECT_AUDIT.md), [roadmap](IMPROVEMENT_ROADMAP.md), [benchmarks](BENCHMARK_RESULTS.md), [workflow history](https://github.com/harshacreate/AIHPRA/actions) and [human checklist](PENDING_HUMAN_TASKS.md) provide the evidence and next steps. Verify the workflow for the exact submission commit.
