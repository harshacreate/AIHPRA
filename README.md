# AIHPRA Security Assurance Studio

Did a developer fix a security issue, or did the page disappear? AIHPRA compares HTTP responses across two releases. When the original page is missing, it keeps the finding open for review.

## My contribution

For my final-year project at HITS Chennai, I studied how missing routes, partial responses and changes of origin affect that decision. I presented the work at ICSACS 2026 as first and corresponding author. The [contribution register](CONTRIBUTION_REGISTER.md) identifies the sources of the code and data and describes where AI tools assisted the work.

## What the tests showed

In a separate [claim verification benchmark](BENCHMARK_RESULTS.md), the structured checks accepted all **72 supported claims** and none of the **252 unsupported claims**. Matching the citation alone let 198 unsupported claims through.

### Limitations

The 324 cases were written for this study. They measure how the checks handle known examples. Independent evaluation on other applications is still pending.

[Inspect the results](benchmarks/reviewer/judgments.csv) · [See the comparison tests](tests/test_review_boundaries.py) · [Run locally](#run-locally)

![Release comparison showing one improved control, three that still need review and five unchanged](docs/screenshots/release-comparison.png)

What it does
------------

- Reviews security headers and cookies in a response.
- Shows which observations support a finding and where evidence is missing.
- Compares two releases to show improvements, regressions and findings that need another check.

## Research extension

The [offline evidence-budget study](research/RESEARCH_GAPS.md) evaluates how a reviewer selects scoped observations. The [synthetic benchmark](DATASET_CARD.md) contains 1,200 cases. On the primary 200-case test, the trained static policy had lower weighted loss than the adaptive policy. Independent validation remains necessary.

Open the Research dashboard in the studio or visit /research/evidence-budget. See [reproduction instructions](REPRODUCIBILITY.md), the [architecture decisions](docs/ARCHITECTURE-RESEARCH.md), the [manuscript draft](paper/main.tex) and the [defense materials](portfolio/DEMONSTRATION.md).

[Research dashboard with synthetic policy comparisons](docs/figures/evidence-budget-dashboard.png)

## SAP BTP audit evidence

The [English/German portfolio guide](docs/SAP_BTP_AUDIT.md) describes the
offline audit-export summarizer and its synthetic demo. It does not connect to
a live SAP tenant.

Run locally
-----------

Install Docker with Docker Compose, then run this command from the project folder.

    docker compose up -d --build --wait

Open [AIHPRA](http://127.0.0.1:8713) and create an account. Open the verification link in the [local inbox](http://127.0.0.1:8714), set a password and sign in.

Open the [guided Atlas demo](http://127.0.0.1:8713/demo) without an account to compare three local responses. In Projects and comparisons, assess the original release, save it as the baseline and compare it with the repaired release.

To stop the services, run this command.

    docker compose stop

Tests
-----

With Docker Compose, Python 3.12 and a recent Node.js release installed, run the checks from the project folder.

    sh scripts/verify_all.sh

The tests use controlled examples. Use live checks only on sites you own or have permission to review.

[Verification guide](docs/VERIFICATION.md) · [Sources and licenses](docs/SOURCES.md)

Project materials
-----------------

[Engineering report](docs/FINAL_REPORT.pdf) · [Presentation](docs/Presentation.pdf) · [Editable slides](docs/Presentation.pptx) · [Contribution summary](docs/Contribution.pdf)

[Benchmark results](BENCHMARK_RESULTS.md) · [Research protocol](RESEARCH_VALIDATION.md) · [Evaluation](FINAL_EVALUATION.md) · [Viva guide](VIVA_PREPARATION.md)

The current results come from controlled examples. Independent application reviews and usability observations are pending. See the [field guide](docs/FIELD-GUIDE.md), [contribution register](CONTRIBUTION_REGISTER.md) and [remaining tasks](PENDING_HUMAN_TASKS.md).
