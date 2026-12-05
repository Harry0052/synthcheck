# Contributing

Issues and pull requests are welcome on https://github.com/Harry0052/synthcheck.

1. Use Python 3.11 or newer. The browser demo tests need Node.js 22 or newer.
2. Install the developer extra: `python -m pip install -e ".[dev]"`.
3. Run `python -m pytest` and `node --test demo/tests/*.test.mjs` before opening a pull request.
4. Keep new clinic-fixture rows fully synthetic. Update `scripts/generate_fixtures.py`, regenerate with `python scripts/generate_fixtures.py`, and adjust the hand-written oracle if a declared count changes.
5. Do not add credentials, access tokens, or data extracted from a real clinical system. Public CMS aggregates and a local Synthea export are the only external inputs, and both are described in `docs/data-sources.md`.
6. Keep the query language an allowlist. Do not pass contract text through to DuckDB as SQL text.
7. If you regenerate the fidelity report, record the Synthea version, seeds, command, cohort size, and CMS file hash in `docs/validation.md`. Do not hand-edit the percentages.

The maintained branch history uses conventional commit subjects (`feat`, `fix`, `docs`, `test`, `ci`).
