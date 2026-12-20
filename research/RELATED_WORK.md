# Related work

The literature review records 24 papers and identifies each source. This page compares adjacent software and frameworks. The study uses independently written code and synthetic data.

| Project | Architecture and relationship | Limit for this study | License |
|---|---|---|---|
| [SciFact](https://github.com/allenai/scifact) | Scientific claim and evidence annotations with a verification pipeline | Textual scientific claims do not encode HTTP capture scope | Apache 2.0 code, CC BY 4.0 claims, ODC-BY 1.0 abstracts |
| [ALCE](https://github.com/princeton-nlp/ALCE) | Retrieval and generation evaluation with citation checks | Citation quality alone does not establish response equivalence | MIT |
| [Ragas](https://github.com/explodinggradients/ragas) | Evaluation components for retrieval-augmented systems | General metrics do not implement this study's capture contract | Apache 2.0 |
| [HTTP Observatory](https://github.com/mozilla/http-observatory) | Evaluates HTTP security configuration | A single assessment does not prove a later release fixed a finding | See upstream license and notices before reuse |

Licenses refer to upstream materials, not to copied code. Review the upstream license at the chosen revision before redistribution. No upstream implementation or dataset is bundled with this study.

## Standards and scope

[NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) informs discussion of validity, reliability and transparency. [NIST SSDF](https://csrc.nist.gov/Pubs/sp/800/218/Final) informs software development practices. [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/) provides application verification requirements. These references guide the traceability matrix and do not certify AIHPRA.
