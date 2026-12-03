# SynthCheck development

- Python CLI: `python -m pip install -e ".[dev]"`, then `python -m pytest`.
- Web demo: `make demo` (127.0.0.1:8000). Tests: `make demo-test`.
- Data: `python scripts/fetch_data.py` regenerates the checked-in public aggregate extract.
- Keep the synthetic-only CLI and real, public aggregate browser demo separate.
- Never add an upload surface, real patient records, freeform SQL, or a clinical claim.
- Run tests before submitting; run `git diff --check` and verify the local web entry point.
