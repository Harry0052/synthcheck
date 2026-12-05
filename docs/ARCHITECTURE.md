# Architecture

The Python CLI validates only declared fully synthetic CSV bundles. The public
browser demo is intentionally isolated; it has no upload pathway and does not
send real aggregates to the synthetic-only bundle loader.

```mermaid
flowchart TD
  B[Fictional CSV bundles] --> V[Manifest and relational checks]
  T[Typed query contract] --> V
  V --> D[Parameterized DuckDB queries]
  D --> R[Contract decisions and JSON or HTML report]
  G[Synthea 4.0.0 CSV export] --> F[Cohort filter and condition crosswalk]
  C[CMS 2017 chronic-condition file] --> F
  F --> M[Prevalence, gap, MAE, RMSE, correlation]
  M --> W[Static demo]
  S[Official CMS enrollment CSV] --> E[Checksum and narrow ETL]
  E --> P[Public state-month extract]
  P --> W
```

```mermaid
erDiagram
  PATIENTS ||--o{ VISITS : has
  VISITS ||--o{ TASKS : has
  PATIENTS {
    string patient_id PK
    string clinic_id
  }
  VISITS {
    string visit_id PK
    string patient_id FK
    string clinic_id
    timestamp visited_on
  }
  TASKS {
    string task_id PK
    string visit_id FK
    string kind
  }
```

The CLI checks PK and FK integrity before an impacted query can run. The
transient DuckDB connection and typed JSON contract need no production schema
migrations. The browser aggregate key is `(period, state)`; the primary access
pattern is equality by that composite key, implemented with a Map.
