# Security traceability

This is a design and evidence mapping, not a certification or a formal conformance assessment.

| Requirement | Control | Reference | Evidence and validation | Limitation |
|---|---|---|---|---|
| Bind claims to evidence | Scope and capture checks | NIST AI RMF validity and reliability | aihpra/evidence_budget.py and tests/test_evidence_budget.py | Synthetic scope identifiers are trusted inputs |
| Avoid unsupported decisions | Abstention and conflicting-sign handling | NIST AI RMF safety and transparency | Research policy tests and frozen study | No formal statistical guarantee |
| Separate evaluation | Group-disjoint splits | NIST AI RMF measurement | scripts/validate_evidence_budget.py and quality.json | Generator assumptions remain shared |
| Reduce container privileges | Non-root runtime and read-only compose filesystem | NIST SSDF secure environments | Dockerfile and compose.yaml | Runtime verification depends on Docker availability |
| Protect application inputs | Existing account and report validation | OWASP ASVS | Existing application tests and docs/VERIFICATION.md | No ASVS certification is claimed |
| Restrict workspace submissions | Analyst and read-only reviewer roles, checked on each request | OWASP ASVS access control | aihpra/migrations.py and tests/test_roles.py | Local database owners control role assignment |

Framework references are intentionally high-level. A future requirements-level review should pin exact framework editions and record independent evidence.
