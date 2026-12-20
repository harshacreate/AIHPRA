# Data dictionary

| Field | Type | Meaning |
|---|---|---|
| id | string | Unique case identifier |
| family | string | Group used for split isolation |
| regime | string | Synthetic environment category, edge, service or legacy |
| scope | string | Intended assessment context |
| capture | string | Intended capture identifier |
| claim_present | Boolean | Property asserted by the claim |
| truth_present | Boolean | Latent generated property value used for evaluation |
| evidence | object | Records keyed by primary, replica, archive and review |
| evidence.*.kind | string | Observation or another record kind |
| evidence.*.scope | string | Context recorded by the source |
| evidence.*.capture | string | Capture recorded by the source |
| evidence.*.complete | Boolean | Whether the record is complete |
| evidence.*.present | Boolean or null | Recorded property value or unavailable |

A support label is derived when claim_present equals truth_present. The policy receives only the selected source outcomes and the regime. Ground truth remains restricted to training and evaluation.
