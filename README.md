AIHPRA Security Assurance Studio
===============================

AIHPRA helps developers check web security findings against HTTP responses and compare two releases. It is my final year cybersecurity project.

## Research extension

The [offline evidence-budget study](research/RESEARCH_GAPS.md) evaluates how a reviewer selects scoped observations. The [synthetic benchmark](DATASET_CARD.md) contains 1,200 cases. On the primary 200-case test, the trained static policy had lower weighted loss than the adaptive policy. Independent validation remains necessary.

Open the Research dashboard in the studio or visit /research/evidence-budget. See [reproduction instructions](REPRODUCIBILITY.md), the [architecture decisions](docs/ARCHITECTURE-RESEARCH.md), the [manuscript draft](paper/main.tex) and the [defense materials](portfolio/DEMONSTRATION.md).

![Research dashboard with synthetic policy comparisons](docs/figures/evidence-budget-dashboard.png)

If a page disappears after an update, there is no response to confirm that the original issue was fixed. AIHPRA keeps that finding open and shows the evidence behind the decision.

What it does
------------

- Reviews security headers and cookies in a response.
- Shows which observations support a finding and where evidence is missing.
- Compares two releases to show improvements, regressions and findings that need another check.

[View a release comparison](docs/screenshots/release-comparison.png)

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
