# SynthCheck

[![Live demo](https://img.shields.io/badge/demo-GitHub%20Pages-1f4a45)](https://harry0052.github.io/synthcheck/)
[![CLI CI](https://github.com/Harry0052/synthcheck/actions/workflows/ci.yml/badge.svg)](https://github.com/Harry0052/synthcheck/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

**Live demo:** https://harry0052.github.io/synthcheck/

The same page is also on the earlier host, https://synthcheck-demo.harrymalhi.chatgpt.site/, until that mirror is retired.

**Language:** Python 3.11 or newer for the clinic checker and the fidelity measurement. The public demo is static HTML, CSS, and JavaScript. No build step.

## The measured gap

**Ischemic Heart Disease is 52.32 points higher than 2017 Medicare.**

Synthea 4.0.0, seed 16, produced 2,511 living Massachusetts patients aged 65–110 on 31 December 2017. Ischemic heart disease is 78.38% in that cohort and 26.06% among Massachusetts fee-for-service Medicare beneficiaries aged 65 and older in the CMS file for the year ending 31 December 2017. The primary code, SNOMED 414545008, is on 1,876 of those 2,511 people. The binomial standard error of the Synthea share is 0.82 points.

Across all 21 published conditions the mean absolute gap is **9.32 percentage points** (RMSE 15.03, correlation 0.73). The generator is not uniformly high. Depression is 0.36% against the CMS rate of 18.40% (9 people). Heart failure is 1.08% against 14.14%. Alzheimer's disease is 0.08 points apart (12.54% versus 12.62%). Twelve of the 21 gaps are wider than 5 points.

![SynthCheck demo: ischemic heart disease is 52.32 points higher than the 2017 CMS Massachusetts rate](docs/images/demo-desktop.png)

The CMS file is a U.S. government work, 236,124 data rows, of which this comparison uses the 21 Massachusetts ages-65+ rows. Synthea is Apache-2.0 and is not bundled. Sources, checksums, and the cohort rule are in [docs/data-sources.md](docs/data-sources.md). The full table is in [docs/validation.md](docs/validation.md).

This is research software, not medical advice, and not a Medicare claims simulator. Synthea's modules are not the CMS claims algorithms. The gap includes that definition difference.

## Architecture

```mermaid
flowchart TD
  subgraph clinic [Python clinic checker]
    Bundles[Fictional CSV bundles] --> Checks[Manifest, keys, and foreign keys]
    Contract[Typed query contract] --> Checks
    Checks --> Duck[Parameterized DuckDB]
    Duck --> Report[JSON or HTML report]
  end
  subgraph fidelity [Public fidelity demo]
    Synthea[Synthea 4.0.0 CSV] --> Measure[Age filter and condition crosswalk]
    Chronic[CMS 2017 chronic conditions] --> Measure
    Measure --> Page[Static page]
    Enroll[CMS monthly enrollment, 153 state-months] --> Page
  end
```

The clinic checker never reads the CMS files. The browser never uploads a file. Details are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Run the demo locally

```bash
make demo
```

Open http://127.0.0.1:8000. Relative URLs are used so the same files work on GitHub Pages under `/synthcheck/`. `make demo-test` runs the Node tests.

## Reproduce the fidelity numbers

The patient-level Synthea CSVs are not in git. They contain synthetic identifiers. With Java 17 or newer, the pinned command is in [docs/data-sources.md](docs/data-sources.md). Then:

```bash
python -m pip install -e .
python -m synthcheck fidelity \
  --synthea-dir /path/to/csv \
  --cms /path/to/CC_R20_P08_v10_D17_WWDSE_Cond.csv \
  --json demo/data/fidelity.json
```

`tests/test_fidelity.py` recomputes the summary from the committed counts and the 21 CMS rows, and checks that this README still quotes the headline.

## Clinic checker

The checker compares two fully synthetic clinic CSV bundles against one typed contract. It checks keys and foreign keys before a small set of aggregate queries, then reports group-level drift against an explicit tolerance.

The bundled fixture keeps patient, visit, and task row counts equal while moving follow-up tasks. Visit-to-follow-up coverage for the `north` clinic in `2024-01` changes from 4/5 (0.8) to 2/5 (0.4) and fails a five-percentage-point tolerance. It does not accept real patient rows.

Requirements: Python 3.11 or newer. Runtime dependency [DuckDB](https://duckdb.org) 1.4.2 (MIT). Tests use pytest 9.2.0 (MIT). The package build uses setuptools 84.2.1 (MIT).

```bash
python -m pip install -e ".[dev]"
python -m synthcheck compare fixtures/reference fixtures/changed \
  --contract fixtures/contract/clinic.json \
  --json reports/demo.json \
  --html reports/demo.html
```

Expected result: exit code `1`. Integrity passes. North coverage fails at absolute delta `0.4`. A saved copy of an earlier run is in `docs/evidence/`. Exit code `0` would mean every declared group was inside tolerance. Exit code `2` means the input cannot be evaluated.

```bash
python -m pytest
node --test demo/tests/*.test.mjs
```

## License

[MIT](LICENSE), copyright 2026 Harry Malhi. Third-party notices are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), and [CHANGELOG.md](CHANGELOG.md).
