# SynthCheck development

- Python CLI: `python -m pip install -e ".[dev]"`, then `python -m pytest`.
- Web demo: `make demo` (127.0.0.1:8000). Tests: `make demo-test`.
- Data: `python scripts/fetch_data.py` regenerates the checked-in Medicare enrollment extract.
- Fidelity: `python -m synthcheck fidelity --synthea-dir <csv dir> --cms <CMS chronic-conditions CSV> --json demo/data/fidelity.json`.
- Keep the synthetic-only clinic CLI separate from the public CMS and Synthea measurement. Do not commit Synthea's patient-level CSV.
- Never add an upload surface, real patient records, freeform SQL, or a clinical claim.
- Run tests before submitting; run `git diff --check` and verify the local web entry point.
