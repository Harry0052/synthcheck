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
  heavier.
- [Synthea](https://github.com/synthetichealth/synthea) 4.0.0 (Apache-2.0, The MITRE Corporation) is the open generator for the fidelity measurement. It is not a Python dependency and it is not vendored. The measured cohort is produced by a pinned jar, seed, and command recorded in `docs/validation.md`. Synthea is not a Medicare claims simulator; the crosswalk and the gap both say so.
- SDV is not used. No clinical extracts or credentials are needed. The CMS files are public aggregates.
