# AIHPRA project audit

## Scope and provenance

The audit used the existing Git checkout at commit 7657ab2 and the local project README. The original local project remains unchanged. The Git checkout was the implementation base because it has recoverable history. Its README identifies the product as AIHPRA Security Assurance Studio. The reviewed documentation does not expand AIHPRA, so this audit does not invent an expansion.

The project checks whether web security findings are supported by captured HTTP response observations and compares releases. A missing route does not establish remediation. An offline SAP BTP audit-export summary is already documented. It does not connect to a live SAP tenant.

## Existing system

| Area | Evidence | Assessment |
|---|---|---|
| Application | aihpra/web.py, site/app.mjs | Flask application and browser interface with existing account and reporting flows |
| Assessment | aihpra/assess.py, aihpra/assurance.py | Structured checks connect findings to scoped response observations |
| Claim review | aihpra/halluscope.py, aihpra/selection.py, aihpra/replay.py | Typed evidence checks and optional local language-model inference have distinct roles |
| Storage and operations | SQLite account storage, Dockerfile, compose.yaml | Local persistence and isolated fixture services exist |
| Evaluation | benchmarks/, scripts/, docs/VERIFICATION.md | Historical authored traces and recorded evaluation artifacts exist |
| SAP | docs/SAP_BTP_AUDIT.md | Synthetic, offline export analysis exists |

The existing structured challenge contains 72 supported and 252 unsupported authored cases. Its reported structured policy supported all 72 and falsely supported none of the 252. The combined historical policy supported 36 of 72 with no false support. These are authored challenge results, not estimates of real-world prevalence or independent effectiveness. The ordinary cohort also did not establish a gain over the ungated comparison. See the retained benchmark artifacts for exact protocols.

## Architecture and maintenance risks

The original code combines application, evidence checking, optional model inference and local fixture operations. Existing project documentation records scope mismatches, incomplete captures, conflicting observations and model sensitivity. The system depends on the quality of its input captures. An observation of one response cannot establish a site-wide property. Model scores are advisory, and historical outputs do not establish reproducibility on every platform.

The local project and Git checkout differ in the README. The local README contains a personal certificate link, which was not copied into the worktree. No external credentials, live tenants or private files were used. This audit did not assess live targets or perform vulnerability discovery.

## Admissions-oriented assessment

This is a qualitative review, not an admissions prediction. The same evidence standard applies to applicants to MIT, Stanford, Carnegie Mellon, ETH Zurich, Toronto, Waterloo, UBC, TUM, NUS, TU Delft, EPFL, Oxford and Cambridge. Program expectations differ, and no institution has reviewed this work.

| Dimension | Initial evidence | Highest-value improvement |
|---|---|---|
| Originality | Scoped evidence handling is useful, but novelty is unestablished | Compare against adjacent research and test a narrow question |
| Technical depth | Typed observations and release comparison | Specify decision rules and failure cases |
| Mathematics | Limited formal objective in the existing presentation | State costs, assumptions and uncertainty explicitly |
| Cybersecurity | HTTP security evidence and release assurance | Preserve scope and demonstrate abstention |
| Engineering | Modular Python, browser UI and container setup | Maintain reproducible contracts and verify deployment |
| Methodology | Authored challenge sets and historical comparisons | Group held-out cases and report negative findings |
| Reproducibility | Versioned artifacts and scripts | Add deterministic regeneration and checksums |
| Applicability | Helps reviewers assess captured evidence | Validate on independently collected, authorized data |
| Open source | Repository documentation and tests | Clarify licensing and external contribution process |
| Publication | A bounded research question is plausible | Obtain independent annotation and external validation |
| Ethics | Local fixtures and limited scope | Document synthetic assumptions and provenance |
| Understanding | Project artifacts support discussion | Be able to reproduce and defend every reported result |

## Direction chosen

The new offline experiment asks whether selecting scoped observations under a budget improves decisions relative to a trained static source order. It extends the existing evidence-review purpose. It does not change the product's live assessment behavior. The pilot is a research prototype and its results do not establish a new general-purpose verification method.
