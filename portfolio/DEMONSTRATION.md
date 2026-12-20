# Demonstration package

## Setup

Start the studio with docker compose up --build --wait. Open the local studio address and visit /research/evidence-budget. The page reads frozen synthetic results. Use the existing studio's controlled example for release comparison. Do not use a third-party site for the demonstration.

## Three-minute script

**0:00–0:35** Explain why a missing page cannot prove a security issue was fixed.

**0:35–1:15** Show the existing controlled release comparison and identify the scoped observation and unresolved state.

**1:15–2:10** Open the research dashboard. Compare adaptive and trained static policies. State the 200-case test size and the observed loss difference.

**2:10–2:40** Select an example and inspect the queried outcomes. Change the budget and observe the saved sensitivity result.

**2:40–3:00** State that the study is synthetic and needs independent validation.

## Ten-minute technical presentation

**0:00–2:00** Describe the original assurance workflow and its evidence contract.

**2:00–4:00** Explain the research question, source costs, budget and abstention.

**4:00–6:00** Walk through the generator, family split, training and policy recursion using docs/ARCHITECTURE-RESEARCH.md.

**6:00–8:00** Present the comparison and no-regime ablation. Explain why the static baseline won on the chosen loss.

**8:00–10:00** Demonstrate the matrix and example explorer. Discuss limitations and the next authorized study.

## Fifteen-minute academic defense

**0:00–3:00** Define the problem and distinguish observation from guidance.

**3:00–6:00** Present related work, the gap and the hypotheses.

**6:00–9:00** Derive the smoothed estimate and weighted loss. Explain the budgeted decision process.

**9:00–12:00** Describe the synthetic generator, split protocol and results.

**12:00–14:00** Discuss confounding, uncertainty and the limits of the five-family bootstrap.

**14:00–15:00** State the next study and what evidence would change the conclusion.

## Showcase

See docs/figures/evidence-budget-dashboard.png and benchmarks/evidence-budget-v1/coverage.svg. The dashboard screenshot is a local capture of synthetic results. The architecture diagram is in docs/ARCHITECTURE-RESEARCH.md.
