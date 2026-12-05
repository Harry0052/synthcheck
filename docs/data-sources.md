# Data sources and lineage

Two public CMS files and one local Synthea run are the measured inputs. The
clinic checker still uses only the fictional fixtures under `fixtures/`.
Nothing here is a patient-level Medicare extract. This project is not
affiliated with CMS or MITRE.

## CMS Specific Chronic Conditions, year ending 2017-12-31

| Item | Value |
| --- | --- |
| Publisher | Centers for Medicare & Medicaid Services |
| File | `CC_R20_P08_v10_D17_WWDSE_Cond.csv` |
| Download | https://data.cms.gov/sites/default/files/2022-01/CC_R20_P08_v10_D17_WWDSE_Cond.csv |
| Catalog title | Specific Chronic Conditions, period ending 2017-12-31 (filename token `D17`) |
| Downloaded | 2026-12-04 |
| Bytes | 20,671,895 |
| Data rows | 236,124 (plus a header) |
| SHA-256 | `b3f364c713383ba4d8be9f188703a1c77e581afbeae0768c0ea2dfcaf5f35d87` |
| Licence | U.S. government work. No U.S. copyright under 17 U.S.C. § 105. Public use file. |
| Dictionary | [Specific Chronic Conditions Data Dictionary](https://data.cms.gov/sites/default/files/2020-12/Specific%20Chronic%20Conditions%20Data%20Dictionary.pdf) |
| Population | Fee-for-service Medicare beneficiaries with Part A and Part B. Medicare Advantage enrollees are excluded because claims are not in this file. |

`Prvlnc` is a proportion on a 0–1 scale. The dictionary describes that ratio as
a prevalence percentage. Hypertension for Massachusetts, ages 65+, all
demographics, is the field value `0.6018`, which is 60.18%. The full file is
not committed. The 21-row slice used by the measurement is
`data/fidelity/cms-massachusetts-65.csv` (Massachusetts, `Bene_Age_Lvl` `65+`,
`Bene_Demo_Lvl` `All`). Rebuild it with `load_cms_rows` in
`synthcheck/fidelity.py` pointed at the full file.

## Synthea 4.0.0 cohort

| Item | Value |
| --- | --- |
| Generator | [Synthea](https://github.com/synthetichealth/synthea) 4.0.0, commit `0185c09ea9d10a822c6f5f3ef9bdcbcbe960c813` |
| Jar | `synthea-with-dependencies.jar` from the v4.0.0 release |
| Jar SHA-256 | `ed43c20ad40ba5c3bc724503a5af032715fe3c491620b766148e7c2361e6ecc1` |
| Licence | Apache-2.0. The MITRE Corporation. Not vendored. |
| Command | `java -Xmx4g -jar synthea-with-dependencies.jar -s 16 -cs 16 -p 2000 -a 65-110 -r 20171231 Massachusetts` with FHIR and C-CDA export off and CSV export limited to `patients.csv,conditions.csv` |
| Finished | 2026-12-04T23:51:13Z. Log line: `Records: total=6007, alive=2000, dead=4007`. `RNG=2000`. `Clinician RNG=5641`. |
| `patients.csv` | 6,007 data rows, 1,869,273 bytes, SHA-256 `ba7e3a4189176f9bbd34869c5b079bec7e4de50d687612bb21267671ab240dcf` |
| `conditions.csv` | 453,460 data rows, 65,929,071 bytes, SHA-256 `da5f294b8c132a8c364c8256525bc0e89ee78a22288cd87155bb4bf03617c738` |

The patient-level files are not committed. They contain synthetic names,
addresses, and SSNs. The committed measurement is the aggregate in
`demo/data/fidelity.json`, the code crosswalk in `data/fidelity/crosswalk.csv`
(70 code rows), and the unmatched descriptions in
`data/fidelity/unmatched.csv` (631 descriptions).

Cohort rule, applied in code: Massachusetts, alive on 2017-12-31 (empty death
date or death date after that day), completed age 65 to 110 on that day.
That keeps 2,511 people: 1,997 with no death date, plus 514 who died after
the reference date. Synthea's own alive count of 2,000 also includes 3 living
patients who were under 65 on 2017-12-31; those three are excluded. Of the
2,511, 1,308 are female and 1,203 are male.

A condition counts when its start date is on or before 2017-12-31 and its stop
date is empty or on or after 2017-01-01, and the description matches the
crosswalk in `synthcheck/fidelity.py`. CMS counts a beneficiary when
fee-for-service claims met that condition's algorithm during the year. The
two definitions are not the same.

## CMS Medicare Monthly Enrollment

| Item | Value |
| --- | --- |
| Dataset | [Medicare Monthly Enrollment](https://data.cms.gov/summary-statistics-on-beneficiary-enrollment/medicare-and-medicaid-reports/medicare-monthly-enrollment), August 2026 distribution |
| File | [Medicare Monthly Enrollment Data_August 2026.csv](https://data.cms.gov/sites/default/files/2026-11/8c142282-f324-449e-8002-cd9ee6fadc95/Medicare%20Monthly%20Enrollment%20Data_August%202026.csv) |
| Bytes | 217,145,420 |
| SHA-256 | `d838710e40aae5a56d8de9c831a53bc9f619104f3db1eb1a5a00389329374689` |
| Licence | U.S. government work. CMS lists the download as a public use file. |
| Dictionary | [Medicare Monthly Enrollment data dictionary](https://data.cms.gov/resources/medicare-monthly-enrollment-dashboard-data-dictionary) |
| Extract | `demo/data/cms-state-enrollment.csv`, 153 data rows (50 states and D.C., March 2016, March 2025, March 2026). SHA-256 `4be5f93d9156ae51e93af3741ba1e7e7ced3477ad46642920754c26a67635b15` |
| Columns kept | period, state, `TOT_BENES`, `MA_AND_OTH_BENES` |

Rebuild the extract with `python3 scripts/fetch_data.py`. The browser joins
snapshots by state and compares plan enrollment divided by total enrollment.
It does not reweight the counts into a national estimate.

## Fictional clinic fixtures

Every row under `fixtures/` was written by `scripts/generate_fixtures.py`
(generator `synthcheck-fixture-generator` 0.1.0, seed 16). Terms are in
`fixtures/DATA_TERMS.md`. These rows are not CMS data and not Synthea output.
