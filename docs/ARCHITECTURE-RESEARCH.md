# Research extension architecture

The existing studio remains the application. The experiment is an offline module that reads synthetic observations and never calls a network service. A read-only route serves the frozen results for inspection.

~~~mermaid
flowchart LR
  G[Seeded synthetic generator] --> D[Family-grouped JSONL splits]
  D --> V[Regeneration and quality checks]
  D --> T[Train policy and static order]
  T --> E[Held-out evaluation]
  D --> E
  E --> R[Frozen JSON and chart]
  R --> A[Read-only Flask endpoint]
  A --> U[Research dashboard]
~~~

## Decision 001

Use a small Python module and standard-library experiment runner. The bounded observation space allows enumeration without a model-serving service. This keeps reproduction feasible on a student laptop. A limitation is that the implementation is tailored to four source types.

## Decision 002

Separate family groups across splits. This reduces direct group leakage, although the generator still shares assumptions between groups. A different generator or independent deployment is needed to test generalization.

## Decision 003

Serve frozen results instead of fitting models in the browser or changing the live assessment path. This keeps the dashboard reproducible and prevents a demonstration from presenting generated scores as live evidence. The trade-off is that the page cannot run new studies.

## Decision 004

Keep the existing Flask and SQLite architecture. The new endpoint is public because its contents are committed synthetic aggregate results. No accounts, credentials or private captures are exposed by this endpoint.
