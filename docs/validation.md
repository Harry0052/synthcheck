# Validation

Access date for the fidelity run and the remeasured clinic suite: 2026-12-04.
The sections below are what was run. They replace the older statement that no
external dataset was used. The clinic fixtures are still fictional. The
fidelity section uses the CMS file and the Synthea export named in
[data sources](data-sources.md).

## Fidelity: Synthea against CMS, Massachusetts, ages 65+

Environment for the generator: OpenJDK 21.0.13, Synthea 4.0.0 jar
`ed43c20ad40ba5c3bc724503a5af032715fe3c491620b766148e7c2361e6ecc1`.
The measurement command was:

```bash
python -m synthcheck fidelity \
  --synthea-dir /path/to/synthea/csv \
  --cms /path/to/CC_R20_P08_v10_D17_WWDSE_Cond.csv \
  --json demo/data/fidelity.json
```

Cohort: 2,511 living Massachusetts patients aged 65–110 on 2017-12-31, from a
run with `-s 16 -cs 16 -p 2000 -a 65-110 -r 20171231 Massachusetts`.
Reference: 21 unsuppressed CMS rows, Massachusetts, age `65+`, demographic
level `All`. CMS `Prvlnc` is kept as a 0–1 proportion (`0.6018` = 60.18%).

Summary, recomputed from the committed counts by `tests/test_fidelity.py`:

| Metric | Value |
| --- | --- |
| Conditions | 21 |
| Mean absolute error | 9.32 percentage points |
| RMSE | 15.03 percentage points |
| Pearson correlation | 0.73 |
| Largest absolute gap | Ischemic heart disease, +52.32 points (78.38% vs 26.06%, 1,968 people, SE 0.82) |

The standard error is the binomial standard error of the Synthea proportion.
CMS rates are treated as fixed. A normal approximation at 0 or 2,511 events
is a poor interval; schizophrenia and autism have a displayed SE of 0.00 for
that reason. The ischemic-heart-disease gap is about 64 times its standard
error, so it is not a small-sample fluke inside this cohort. It is still not
a pure estimate of algorithmic error: Synthea modules are not the CMS claims
rules.

| Condition | CMS | Synthea | Patients | Gap (pp) | SE (pp) |
| --- | --- | --- | --- | --- | --- |
| Ischemic Heart Disease | 26.06% | 78.38% | 1,968 | +52.32 | 0.82 |
| Osteoporosis | 8.31% | 34.29% | 861 | +25.98 | 0.95 |
| Diabetes | 23.78% | 41.90% | 1,052 | +18.12 | 0.98 |
| Depression | 18.40% | 0.36% | 9 | -18.04 | 0.12 |
| Heart Failure | 14.14% | 1.08% | 27 | -13.06 | 0.21 |
| Hypertension | 60.18% | 49.06% | 1,232 | -11.12 | 1.00 |
| Arthritis | 32.20% | 22.66% | 569 | -9.54 | 0.84 |
| Drug/Substance Abuse | 1.62% | 10.31% | 259 | +8.69 | 0.61 |
| COPD | 10.91% | 3.39% | 85 | -7.52 | 0.36 |
| Cancer | 10.65% | 17.60% | 442 | +6.95 | 0.76 |
| Chronic Kidney Disease | 24.80% | 31.66% | 795 | +6.86 | 0.93 |
| Asthma | 5.68% | 0.24% | 6 | -5.44 | 0.10 |
| Atrial Fibrillation | 11.34% | 7.33% | 184 | -4.01 | 0.52 |
| Stroke | 3.95% | 0.16% | 4 | -3.79 | 0.08 |
| Schizophrenia and Other Psychotic Disorders | 2.31% | 0.00% | 0 | -2.31 | 0.00 |
| Hyperlipidemia | 49.84% | 50.94% | 1,279 | +1.10 | 1.00 |
| Hepatitis (Chronic Viral B & C) | 0.55% | 0.08% | 2 | -0.47 | 0.06 |
| Alcohol Abuse | 2.42% | 2.27% | 57 | -0.15 | 0.30 |
| Alzheimer's Disease/Dementia | 12.62% | 12.54% | 315 | -0.08 | 0.66 |
| Autism Spectrum Disorders | 0.05% | 0.00% | 0 | -0.05 | 0.00 |
| HIV/AIDS | 0.15% | 0.12% | 3 | -0.03 | 0.07 |

Twelve of the 21 absolute gaps are wider than 5 percentage points. Alzheimer's
disease (0.08 points), alcohol abuse (0.15), and hyperlipidemia (1.10) land
close to the published rates. Depression and heart failure are the large gaps
in the other direction.

Ischemic heart disease is not an artifact of counting bypass history. The
primary code, SNOMED `414545008` "Ischemic heart disease (disorder)", is on
1,876 of the 2,511 people. History of infarction and history of bypass are
also mapped, and they do not create the result on their own. Cancer is only
breast, colorectal, lung, and prostate, including carcinoma in situ of those
sites, and excluding metastases, skin, and suspected cancer. Prediabetes,
unhealthy alcohol drinking, and screening encounters are unmatched on purpose.
The unmatched list is `data/fidelity/unmatched.csv`.

What this does not show: a national Medicare population, Medicare Advantage,
a claims replay, or a ranking of generators. Sex is 1,308 female and 1,203
male in the cohort. The CMS rates are not sex-adjusted. People who died during
2017 are in the CMS file and are not in this cohort.

## Clinic checker

Re-run on 2026-12-04. Host Linux, Python 3.12.3, DuckDB 1.4.2, pytest 9.2.0,
Node.js 22.23.5.

```bash
python -m pip install -e ".[dev]"
python -m pytest
node --test demo/tests/*.test.mjs
```

Observed: `22 passed` in pytest, and 8 passed in the Node test runner.
The 17 clinic tests are unchanged in what they assert. Five more tests cover
the fidelity math, the crosswalk, and the committed CMS slice
(hypertension `0.6018`, diabetes `0.2378`, autism `0.0005`).

Five in-process comparisons of `fixtures/reference` and `fixtures/changed`
took 0.0783, 0.0632, 0.0621, 0.0632, and 0.0591 seconds. The budget remains
5 seconds for this fixture. The 2026-11-23 OSV.dev check was not repeated.

The hand oracle is still `fixtures/oracle/reference_vs_changed.json`. North
coverage in 2024-01 is 4/5 versus 2/5, absolute delta 0.4, against a tolerance
of 0.05. The browser enrollment check, on the 153-row extract, flags 49 of 51
areas from March 2016 to March 2026 at 5 points, and only Vermont from March
2025 to March 2026 (change -18.09 points). California's March 2016 share is
2,374,000 / 5,759,553 and its March 2026 share is 3,697,768 / 7,224,130,
displayed as +9.97 points. A tolerance of 9.96 fails that row and 9.97 passes.
Those decisions are asserted in `demo/tests/aggregate.test.mjs`.

## Limits that are still true

- The clinic checker will not detect a privacy failure, a linkage, or a wrong
  clinical code.
- A passing fidelity correlation does not make a synthetic file safe to treat
  as Medicare claims.
- The performance numbers are local timings, not a certified throughput.
