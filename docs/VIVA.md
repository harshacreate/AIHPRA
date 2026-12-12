# Six-minute examiner demonstration

Ready a signed-in local account at Projects and comparisons. Use a fresh fixture baseline and locate **Benchmarks → Viva case 240** in advance. Start the timer after setup. All observations below come from the bundled project.

| Time | Show and say |
|---|---|
| 0:00–0:50 | Select **Assess original**. Open **Content Security Policy**. “This Atlas response lacks an enforcing CSP header. Here are its observation ID, response scope and captured value. I can support that statement about this response.” Promote the baseline. |
| 0:50–1:50 | Return to Projects, select **Assess repaired release** and **Compare with baseline**. Show the CSP row and its before/after evidence. “The enforcing header appeared on a comparable response. This is one observed repair.” Show the separate static-host trial if asked about exercising real HTTP. |
| 1:50–2:40 | Select **Assess missing route** and compare with the original. Read the HTTP 404 and nine incomparable controls. “The earlier CSP finding remains unresolved. To close it, I need a comparable successful response.” |
| 2:40–3:40 | Open the paired challenge results. Both structured versions judged all 324 correctly, but the frozen version added an unnecessary fault in 72 cases. Filter case 240. The cookie claim cited mixed-content evidence. The current diagnosis is citation drift. The older verifier counted generic uncertainty too. The published family result was 7/8. The slide now has a truncation diagnosis; its 8/8 development replay is separate from 12/12 exact diagnoses on fresh fixtures. |
| 3:40–4:40 | Open **Benchmarks → Viva case 240** to display the two platform records. The expected judgment is insufficient evidence. Native macOS labeled the unrelated premise contradictory with score 0.8342. Docker scored contradiction 0.6972, below the 0.70 cutoff, and abstained. The structured gate withheld on both. The scores are classifier outputs, not calibrated attack probabilities. |
| 4:40–5:25 | In Projects, select **Compare HTTP with HTTPS**. Read the incompatible origins. Select **Assess new HTTPS baseline**, inspect the capture and **Promote baseline**. Open **Assess later HTTPS release** and **Compare with baseline** to show the CSP repair. The historical comparator recognized 8/9 underlying repairs, with zero false improvements among 36 nonrepairs. |
| 5:25–6:00 | Open the [contribution summary](Contribution.pdf) and [field guide](FIELD-GUIDE.md). In Benchmarks, the response replay shows why a clean prefix is withheld while an HTTP audio reference already supports a finding. “The current evidence is controlled. The next test freezes applications as groups and requires two independent reviewers before predictions. Human accuracy and task-completion rates are pending.” Explain the distinction between the archived conference scanner experiment and the passive Studio. |

**CLI fallback** (run from the project folder):

```sh
docker compose exec -T studio sh -c 'python -m aihpra.cli demo before > /tmp/viva-original.json'
docker compose exec -T studio sh -c 'python -m aihpra.cli demo after > /tmp/viva-repair.json'
docker compose exec -T studio sh -c 'python -m aihpra.cli demo lost > /tmp/viva-lost.json'
docker compose exec -T studio python -m aihpra.cli compare /tmp/viva-original.json /tmp/viva-repair.json
docker compose exec -T studio python -m aihpra.cli compare /tmp/viva-original.json /tmp/viva-lost.json
docker compose exec -T studio python -m scripts.distinction_study /tmp/viva-probe --probe-only
docker compose exec -T studio python -m json.tool /tmp/viva-probe/case-240.json
```

Offline alternative
-------------------

Open the [local walkthrough](http://127.0.0.1:8713/demo) after setup. It needs no account. If services are unavailable, present the saved comparison and [PDF slides](Presentation.pdf). For case 240, the additional CPU probe gave 0.715583 on both systems with graph optimization off. Leave the original policy unchanged. See the [practice questions](../VIVA_PREPARATION.md).
