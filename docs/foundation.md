# Open foundations

- **DuckDB** ([upstream](https://github.com/duckdb/duckdb), MIT) remains the
  CLI's in-process analytical engine. Its typed parameter binding and SQL support
  fit a small explicit DSL. Keep flagged values as parameters and turn external
  file access off.
- **pytest** ([upstream](https://github.com/pytest-dev/pytest), MIT) remains the
  CLI test runner for the purely synthetic regressions.
- **Node.js test runner and browser platform APIs** replace unnecessary UI
  dependencies for the read-only demo. The exact tolerance arithmetic uses
  standard BigInt cross-products before display rounding.
- Great Expectations and pandera provide broad validation but are not substitutes
  for the specific two-bundle aggregate contract and make the standalone demo
  heavier. SDV and Synthea are synthetic data generators; neither is necessary
  to show observed CMS aggregate enrollment, and neither is used as validation
  evidence for that observed data. No clinical extracts or credentials are needed.
