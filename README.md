AIHPRA Security Assurance Studio
===============================

AIHPRA helps developers check web security findings against HTTP responses and compare two releases. It is my final year cybersecurity project.

If a page disappears after an update, there is no response to confirm that the original issue was fixed. AIHPRA keeps that finding open and shows the evidence behind the decision.

What it does
------------

- Reviews security headers and cookies in a response.
- Shows which observations support a finding and where evidence is missing.
- Compares two releases to show improvements, regressions and findings that need another check.

[View a release comparison](docs/screenshots/release-comparison.png)

Run locally
-----------

Install Docker with Docker Compose, then run this command from the project folder.

    docker compose up -d --build --wait

Open [AIHPRA](http://127.0.0.1:8713) and create an account. Open the verification link in the [local inbox](http://127.0.0.1:8714), set a password and sign in.

The included Atlas demo lets you try a review without connecting to an external website. In Projects and comparisons, assess the original release, save it as the baseline and compare it with the repaired release.

To stop the services, run this command.

    docker compose stop

Tests
-----

With Docker, Python 3 and Node.js installed, run the checks from the project folder.

    sh scripts/verify.sh

The tests use controlled examples. Use live checks only on sites you own or have permission to review.

[Verification guide](docs/VERIFICATION.md) · [Sources and licenses](docs/SOURCES.md)
