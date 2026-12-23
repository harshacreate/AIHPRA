# When a warning disappears, what changed?

[Try the Lumen Library example](https://aihpra.pages.dev/#report) · [Watch the walkthrough](https://harshacreate.github.io/harshacreate/#research)

In the sample report, the account page first loads without a script policy. In the next release the page is missing. The warning has disappeared but the original page cannot be checked. The catalogue, by contrast, is available in both releases and its revised response supplies evidence of a fix.

## Conference study

**AIHPRA: Evidence-Led Multi-Agent Assessment for Web Application Security**

Harsha S. Malepati, Sayed K. Musharaf, Sameer Basha, Saifullah A and P. Aileen Chris. ICSACS 2026, paper 246. Presented on 18 December 2026. Accepted for the proceedings, publication pending.

| Question | Result in the 45 constructed response pairs |
| --- | --- |
| Did the method recognize the repairs? | 8 of 9. A move from HTTP to HTTPS changed the origin and left one repair unconfirmed. |
| Did it wrongly declare another case fixed? | 0 of the 36 other pairs. This small benchmark cannot establish a real-world error rate. |
| How often did it defer? | 20 of 45. Nine routes were missing, nine responses were partial and two origins changed. |

Deferrals overlap the first two rows. The 20 include the unconfirmed repair and 19 other pairs.

## Method

```mermaid
flowchart TD
    A[Earlier observation] --> C{Same page and scope with sufficient evidence?}
    B[Later observation] --> C
    C -->|No| D[Defer and show the missing evidence]
    C -->|Yes| E[Compare the recorded property]
    E --> F[Report the change or persistence]
    D --> G[Review the supporting record]
    F --> G
```

## Other experiments

- The [claim verification benchmark](BENCHMARK_RESULTS.md) uses 324 authored claims. Its unit is a claim, not a response pair.
- The [evidence-budget pilot](research/RESEARCH_GAPS.md) uses 1,200 synthetic cases. A fixed order learned from training data had lower loss than an adaptive policy on the primary 200-case test. The result varied across splits. [Reproduction instructions](REPRODUCIBILITY.md) describe this separate pilot.
- The public browser demo illustrates the decisions. Its sample data and interface can evolve independently of the presented study.

## My role

I’m Harsha S. Malepati, the first and corresponding author. For my final-year project I studied the effect of missing routes, partial captures and origin changes on decisions across releases. I presented the work at ICSACS 2026. The paper has five authors. The [contribution register](CONTRIBUTION_REGISTER.md) records source provenance, AI assistance and open verification items. The walkthrough uses synthetic narration.

## Independent evaluation plan

This is a proposed study. No independent results are claimed.

1. Have a reviewer select previously unseen, authorized or fictional archived examples with known outcomes. Keep examples used in development out of the pilot.
2. Before scoring, have the reviewer label each pair as fixed, unresolved or insufficient evidence. Record why. Keep those labels separate from the tool output.
3. Compare a baseline that equates a disappeared warning with a fix against the evidence-based method on the same cases. Record false confirmations, correctly recognized repairs, deferrals and denominators.
4. For any disagreement, keep the original judgment and document the review. Report a failure alongside the aggregate counts. Only publish anonymized evidence with permission.
5. In a separate usability study, compare accuracy and review time with and without explanations for deferred cases.
