"""Compare a Synthea cohort with published CMS chronic-condition prevalence.

The CMS file stores a proportion in ``Prvlnc`` (hypertension at ages 65+ is
0.5979, which is 59.79%). The data dictionary calls that ratio a prevalence
percentage. This module keeps the file's 0–1 scale and reports gaps in
percentage points.

Condition assignment is an explicit name crosswalk, not a tuned fit. A
description may count toward more than one CMS category when it names both
(diabetic kidney disease is diabetes and chronic kidney disease).
"""

from __future__ import annotations

import csv
import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from synthcheck.errors import InvalidInput

REFERENCE_DATE = date(2017, 12, 31)
YEAR_START = date(2017, 1, 1)
AGE_MIN = 65
AGE_MAX = 110
STATE = "Massachusetts"
CMS_GEO = "Massachusetts"
CMS_AGE = "65+"
CENT = Decimal("0.01")
EIGHT = Decimal("0.00000001")

# CMS Bene_Cond labels in the 2017 Specific Chronic Conditions file.
CMS_CONDITIONS = (
    "Alcohol Abuse",
    "Alzheimer's Disease/Dementia",
    "Arthritis",
    "Asthma",
    "Atrial Fibrillation",
    "Autism Spectrum Disorders",
    "COPD",
    "Cancer",
    "Chronic Kidney Disease",
    "Depression",
    "Diabetes",
    "Drug/Substance Abuse",
    "HIV/AIDS",
    "Heart Failure",
    "Hepatitis (Chronic Viral B & C)",
    "Hyperlipidemia",
    "Hypertension",
    "Ischemic Heart Disease",
    "Osteoporosis",
    "Schizophrenia and Other Psychotic Disorders",
    "Stroke",
)


@dataclass(frozen=True)
class Rule:
    condition: str
    include: tuple[str, ...]
    exclude: tuple[str, ...] = ()


RULES: tuple[Rule, ...] = (
    Rule("Diabetes", ("diabetes mellitus",), ("prediabetes", "gestational", "screening")),
    Rule(
        "Hypertension",
        ("essential hypertension", "hypertension (disorder)"),
        ("pulmonary", "portal", "white coat", "intraocular", "venous"),
    ),
    Rule(
        "Hyperlipidemia",
        ("hyperlipidemia", "hypertriglyceridemia", "hypercholesterolemia"),
        ("family history",),
    ),
    Rule(
        "COPD",
        ("chronic obstructive bronchitis", "chronic obstructive pulmonary", "pulmonary emphysema"),
        ("sleep apnea",),
    ),
    Rule("Asthma", ("asthma",), ("chronic obstructive",)),
    Rule(
        "Heart Failure",
        ("heart failure",),
        ("kidney failure", "renal failure", "hepatic failure"),
    ),
    Rule(
        "Ischemic Heart Disease",
        (
            "ischemic heart disease",
            "myocardial infarction",
            "coronary artery bypass",
            "coronary arteriosclerosis",
            "preinfarction syndrome",
            "angina",
        ),
        ("abnormal findings", "family history"),
    ),
    Rule(
        "Chronic Kidney Disease",
        (
            "chronic kidney disease",
            "end-stage renal disease",
            "disorder of kidney due to diabetes mellitus",
        ),
        ("transplant", "awaiting transplantation", "injury of kidney", "postoperative renal failure"),
    ),
    Rule(
        "Depression",
        ("depressive disorder", "major depression", "dysthymia"),
        ("screening", "family history"),
    ),
    Rule(
        "Alzheimer's Disease/Dementia",
        ("alzheimer", "dementia"),
        ("family history of",),
    ),
    Rule(
        "Stroke",
        (
            "cerebral infarction",
            "cerebrovascular accident",
            "stroke (disorder)",
            "hemorrhagic stroke",
            "ischemic stroke",
            "transient ischemic attack",
            "transient cerebral ischemia",
        ),
        ("cerebral palsy",),
    ),
    Rule("Arthritis", ("osteoarthritis", "rheumatoid arthritis"), ("septic",)),
    Rule("Osteoporosis", ("osteoporosis (disorder)",), ()),
    Rule("Atrial Fibrillation", ("atrial fibrillation", "atrial flutter"), ()),
    Rule(
        "Alcohol Abuse",
        ("alcoholism", "alcohol abuse", "alcohol dependence"),
        ("unhealthy alcohol", "drinking behavior", "family history"),
    ),
    Rule(
        "Drug/Substance Abuse",
        ("drug abuse", "opioid abuse", "opioid dependence", "substance abuse", "heroin abuse"),
        ("overdose", "screening"),
    ),
    Rule(
        "Schizophrenia and Other Psychotic Disorders",
        ("schizophrenia", "schizoaffective", "psychotic disorder"),
        (),
    ),
    Rule("HIV/AIDS", ("human immunodeficiency virus", "acquired immunodeficiency"), ()),
    Rule(
        "Hepatitis (Chronic Viral B & C)",
        (
            "chronic viral hepatitis",
            "chronic hepatitis b",
            "chronic hepatitis c",
            "type b viral hepatitis",
            "type c viral hepatitis",
        ),
        ("acute", "hepatitis a"),
    ),
    Rule("Autism Spectrum Disorders", ("autism", "autistic disorder"), ("family history",)),
)

_CANCER_SITES = ("breast", "prostate", "colon", "rectum", "rectosigmoid", "bronchus", "lung")
_CANCER_BLOCK = (
    "suspected",
    "benign",
    "uncertain behavior",
    "metastatic",
    "secondary malignant",
    "screening",
    "family history",
    "skin",
)


def conditions_for_description(description: str) -> list[str]:
    """Return CMS categories this Synthea condition description counts toward."""
    low = " ".join(description.lower().split())
    matched = [rule.condition for rule in RULES if _rule_matches(rule, low)]
    if _is_cms_cancer(low):
        matched.append("Cancer")
    return matched


def _rule_matches(rule: Rule, low: str) -> bool:
    if any(item in low for item in rule.exclude):
        return False
    return any(item in low for item in rule.include)


def _is_cms_cancer(low: str) -> bool:
    """CMS labels this category Cancer and defines it as breast, colorectal, lung, and prostate."""
    if any(item in low for item in _CANCER_BLOCK):
        return False
    site = any(item in low for item in _CANCER_SITES)
    named = "malignant" in low or "carcinoma" in low or "cancer" in low
    prostate_module = low == "neoplasm of prostate (disorder)"
    return (site and named) or prostate_module


def completed_age(born: date, on: date) -> int:
    return on.year - born.year - ((on.month, on.day) < (born.month, born.day))


def parse_iso_date(value: str) -> date | None:
    text = value.strip()
    if not text:
        return None
    try:
        return datetime.strptime(text[:10], "%Y-%m-%d").date()
    except ValueError as exc:
        raise InvalidInput("bad_date", f"Expected an ISO date, got {value!r}") from exc


def in_cohort(birth: date, death: date | None, state: str) -> bool:
    if state != STATE:
        return False
    if death is not None and death <= REFERENCE_DATE:
        return False
    age = completed_age(birth, REFERENCE_DATE)
    return AGE_MIN <= age <= AGE_MAX


def overlaps_reference_year(start: date, stop: date | None) -> bool:
    if start > REFERENCE_DATE:
        return False
    if stop is not None and stop < YEAR_START:
        return False
    return True


def load_cms_rows(path: Path) -> list[tuple[str, Decimal]]:
    """Load Massachusetts ages-65+ prevalence, or a two-column extract of that slice."""
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        if "Bene_Cond" in fieldnames:
            selected = _cms_slice(reader)
        elif fieldnames[:2] == ["condition", "prevalence"]:
            selected = [(row["condition"], Decimal(row["prevalence"])) for row in reader]
        else:
            raise InvalidInput("cms_columns", "Unrecognized CMS chronic-condition columns")
    found = {name: value for name, value in selected}
    if set(found) != set(CMS_CONDITIONS) or len(selected) != len(CMS_CONDITIONS):
        raise InvalidInput(
            "cms_rows",
            f"Expected the 21 Massachusetts 65+ conditions, found {len(selected)}",
        )
    for name, value in found.items():
        if value < 0 or value > 1:
            raise InvalidInput("cms_prevalence", f"{name} prevalence {value} is outside 0–1")
    return [(name, found[name]) for name in CMS_CONDITIONS]


def _cms_slice(reader: csv.DictReader) -> list[tuple[str, Decimal]]:
    rows: list[tuple[str, Decimal]] = []
    for row in reader:
        if (
            row["Bene_Geo_Lvl"] == "State"
            and row["Bene_Geo_Desc"] == CMS_GEO
            and row["Bene_Age_Lvl"] == CMS_AGE
            and row["Bene_Demo_Lvl"] == "All"
            and row["Bene_Demo_Desc"] == "All"
        ):
            rows.append((row["Bene_Cond"], Decimal(row["Prvlnc"])))
    return rows


@dataclass
class CohortCounts:
    patients: int
    female: int
    male: int
    other_sex: int
    by_condition: dict[str, int]
    codes: dict[str, set[tuple[str, str]]]
    unmatched: dict[tuple[str, str], int]


def count_synthea(patients_csv: Path, conditions_csv: Path) -> CohortCounts:
    cohort: dict[str, str] = {}
    female = male = other = 0
    with patients_csv.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            birth = parse_iso_date(row["BIRTHDATE"])
            if birth is None:
                raise InvalidInput("bad_date", "A patient row is missing BIRTHDATE")
            if not in_cohort(birth, parse_iso_date(row["DEATHDATE"]), row["STATE"]):
                continue
            cohort[row["Id"]] = row["GENDER"]
            if row["GENDER"] == "F":
                female += 1
            elif row["GENDER"] == "M":
                male += 1
            else:
                other += 1
    if not cohort:
        raise InvalidInput("empty_cohort", "No living Massachusetts patients aged 65–110")

    patients_by_condition: dict[str, set[str]] = {name: set() for name in CMS_CONDITIONS}
    codes: dict[str, set[tuple[str, str]]] = {name: set() for name in CMS_CONDITIONS}
    unmatched: dict[tuple[str, str], int] = defaultdict(int)
    with conditions_csv.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            patient = row["PATIENT"]
            if patient not in cohort:
                continue
            start = parse_iso_date(row["START"])
            if start is None:
                continue
            if not overlaps_reference_year(start, parse_iso_date(row["STOP"])):
                continue
            matched = conditions_for_description(row["DESCRIPTION"])
            if not matched:
                key = (row["CODE"], row["DESCRIPTION"])
                unmatched[key] += 1
                continue
            for condition in matched:
                patients_by_condition[condition].add(patient)
                codes[condition].add((row["CODE"], row["DESCRIPTION"]))
    return CohortCounts(
        patients=len(cohort),
        female=female,
        male=male,
        other_sex=other,
        by_condition={name: len(patients_by_condition[name]) for name in CMS_CONDITIONS},
        codes=codes,
        unmatched=dict(unmatched),
    )


def build_report(cms_rows: list[tuple[str, Decimal]], counts: CohortCounts) -> dict:
    cohort_n = Decimal(counts.patients)
    conditions = []
    signed_errors = []
    for name, cms_p in cms_rows:
        patients = counts.by_condition[name]
        synthea_p = Decimal(patients) / cohort_n
        signed = (synthea_p - cms_p) * 100
        absolute = abs(signed)
        proportion = float(synthea_p)
        se = Decimal(str(math.sqrt(proportion * (1 - proportion) / counts.patients))) * 100
        conditions.append(
            {
                "condition": name,
                "cms_prevalence": _plain(cms_p),
                "cms_prevalence_display": _pct(cms_p),
                "synthea_patients": patients,
                "synthea_prevalence": _plain(synthea_p),
                "synthea_prevalence_display": _pct(synthea_p),
                "signed_error_pp": _plain(signed),
                "signed_error_pp_display": _signed(signed),
                "absolute_error_pp": _plain(absolute),
                "absolute_error_pp_display": _pp(absolute),
                "standard_error_pp": _plain(se),
                "standard_error_pp_display": _pp(se),
                "exceeds_sampling_interval": absolute > Decimal("1.96") * se,
                "code_count": len(counts.codes[name]),
            }
        )
        signed_errors.append(signed)
    ranked = sorted(conditions, key=lambda row: (-Decimal(row["absolute_error_pp"]), row["condition"]))
    largest = ranked[0]
    mae = sum((Decimal(row["absolute_error_pp"]) for row in conditions), Decimal(0)) / len(conditions)
    rmse = (
        sum((Decimal(row["signed_error_pp"]) ** 2 for row in conditions), Decimal(0)) / len(conditions)
    ).sqrt()
    correlation = _pearson(
        [Decimal(row["cms_prevalence"]) for row in conditions],
        [Decimal(row["synthea_prevalence"]) for row in conditions],
    )
    summary = {
        "conditions": len(conditions),
        "mean_absolute_error_pp": _plain(mae),
        "mean_absolute_error_pp_display": _pp(mae),
        "rmse_pp": _plain(rmse),
        "rmse_pp_display": _pp(rmse),
        "pearson_r": None if correlation is None else _plain(correlation),
        "pearson_r_display": "unavailable" if correlation is None else _pp(correlation),
        "largest_gap": {
            "condition": largest["condition"],
            "signed_error_pp": largest["signed_error_pp"],
            "signed_error_pp_display": largest["signed_error_pp_display"],
            "absolute_error_pp": largest["absolute_error_pp"],
            "absolute_error_pp_display": largest["absolute_error_pp_display"],
            "cms_prevalence_display": largest["cms_prevalence_display"],
            "synthea_prevalence_display": largest["synthea_prevalence_display"],
            "synthea_patients": largest["synthea_patients"],
            "direction": "higher" if Decimal(largest["signed_error_pp"]) > 0 else "lower",
        },
    }
    return {"summary": summary, "conditions": ranked}


def finding_headline(report: dict) -> str:
    gap = report["summary"]["largest_gap"]
    return (
        f"{gap['condition']} is {gap['absolute_error_pp_display']} points "
        f"{gap['direction']} than 2017 Medicare."
    )


def finding_sentence(report: dict, cohort_patients: int) -> str:
    gap = report["summary"]["largest_gap"]
    summary = report["summary"]
    return (
        f"Synthea 4.0.0, seed 16, produced {cohort_patients:,} living Massachusetts patients "
        f"aged 65–110 on 31 December 2017. {gap['condition']} is {gap['synthea_prevalence_display']} "
        f"in that cohort and {gap['cms_prevalence_display']} among Massachusetts fee-for-service "
        f"Medicare beneficiaries aged 65 and older in the CMS file for the year ending 31 December 2017, "
        f"{gap['absolute_error_pp_display']} percentage points {gap['direction']}. "
        f"Across all {summary['conditions']} published conditions, the mean absolute gap is "
        f"{summary['mean_absolute_error_pp_display']} percentage points "
        f"(RMSE {summary['rmse_pp_display']}, correlation {summary['pearson_r_display']})."
    )


def _plain(value: Decimal) -> str:
    return format(value.quantize(EIGHT, rounding=ROUND_HALF_UP), "f")


def _pp(value: Decimal) -> str:
    return f"{value.quantize(CENT, rounding=ROUND_HALF_UP):.2f}"


def _signed(value: Decimal) -> str:
    return f"{value.quantize(CENT, rounding=ROUND_HALF_UP):+.2f}"


def _pct(value: Decimal) -> str:
    return f"{(value * 100).quantize(CENT, rounding=ROUND_HALF_UP):.2f}%"


def _pearson(xs: list[Decimal], ys: list[Decimal]) -> Decimal | None:
    n = len(xs)
    if n < 3:
        return None
    mean_x = sum(xs, Decimal(0)) / n
    mean_y = sum(ys, Decimal(0)) / n
    num = sum(((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)), Decimal(0))
    var_x = sum(((x - mean_x) ** 2 for x in xs), Decimal(0))
    var_y = sum(((y - mean_y) ** 2 for y in ys), Decimal(0))
    if var_x == 0 or var_y == 0:
        return None
    return num / (var_x.sqrt() * var_y.sqrt())
