"""Fidelity math, the CMS crosswalk, and the published measurement."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from synthcheck.errors import InvalidInput
from synthcheck.fidelity import (
    CMS_CONDITIONS,
    CohortCounts,
    build_report,
    completed_age,
    conditions_for_description,
    count_synthea,
    finding_headline,
    finding_sentence,
    in_cohort,
    load_cms_rows,
    overlaps_reference_year,
)

ROOT = Path(__file__).resolve().parents[1]


def test_crosswalk_keeps_lookalikes_out_and_counts_real_categories():
    assert conditions_for_description("Prediabetes (finding)") == []
    assert conditions_for_description("Unhealthy alcohol drinking behavior (finding)") == []
    assert conditions_for_description("Acute bronchitis (disorder)") == []
    assert conditions_for_description("Obstructive sleep apnea syndrome (disorder)") == []
    assert conditions_for_description("Cerebral palsy (disorder)") == []
    assert conditions_for_description("Malignant neoplasm of tongue  unspecified") == []
    assert conditions_for_description("Metastatic malignant neoplasm to prostate (disorder)") == []
    assert conditions_for_description("Suspected prostate cancer (situation)") == []
    assert conditions_for_description("Benign neoplasm of lip") == []
    assert conditions_for_description("Encounter for screening for depression") == []
    assert conditions_for_description("Abnormal findings diagnostic imaging heart+coronary circulat (finding)") == []
    assert conditions_for_description("Osteoporotic fracture of bone (disorder)") == []
    assert conditions_for_description("Microalbuminuria due to type 2 diabetes mellitus (disorder)") == ["Diabetes"]
    assert conditions_for_description("Essential hypertension (disorder)") == ["Hypertension"]
    assert conditions_for_description("Pulmonary emphysema (disorder)") == ["COPD"]
    assert conditions_for_description("Chronic obstructive bronchitis (disorder)") == ["COPD"]
    assert conditions_for_description("Major depressive disorder (disorder)") == ["Depression"]
    assert conditions_for_description("History of myocardial infarction (situation)") == ["Ischemic Heart Disease"]
    assert conditions_for_description("Dependent drug abuse (disorder)") == ["Drug/Substance Abuse"]
    assert conditions_for_description("Osteoporosis (disorder)") == ["Osteoporosis"]
    assert conditions_for_description("Familial Alzheimer's disease of early onset (disorder)") == [
        "Alzheimer's Disease/Dementia"
    ]
    assert conditions_for_description("Human immunodeficiency virus infection (disorder)") == ["HIV/AIDS"]
    assert conditions_for_description("Carcinoma in situ of prostate (disorder)") == ["Cancer"]
    assert conditions_for_description("Neoplasm of prostate (disorder)") == ["Cancer"]
    assert conditions_for_description("Non-small cell lung cancer (disorder)") == ["Cancer"]
    assert conditions_for_description("Malignant neoplasm of unspecified site of unspecified male breast") == ["Cancer"]
    both = conditions_for_description("Disorder of kidney due to diabetes mellitus (disorder)")
    assert both == ["Diabetes", "Chronic Kidney Disease"]


def test_age_and_cohort_use_the_cms_reference_date():
    assert completed_age(date(1952, 12, 31), date(2017, 12, 31)) == 65
    assert completed_age(date(1953, 1, 1), date(2017, 12, 31)) == 64
    assert in_cohort(date(1940, 6, 1), None, "Massachusetts")
    assert not in_cohort(date(1940, 6, 1), date(2017, 6, 1), "Massachusetts")
    assert in_cohort(date(1940, 6, 1), date(2018, 1, 1), "Massachusetts")
    assert not in_cohort(date(1960, 1, 1), None, "Massachusetts")
    assert not in_cohort(date(1940, 6, 1), None, "Texas")
    assert overlaps_reference_year(date(2016, 1, 1), None)
    assert not overlaps_reference_year(date(2018, 1, 1), None)
    assert not overlaps_reference_year(date(2010, 1, 1), date(2016, 12, 31))
    assert overlaps_reference_year(date(2010, 1, 1), date(2017, 1, 1))
    assert overlaps_reference_year(date(2017, 6, 1), date(2017, 6, 2))


def test_count_and_report_on_a_four_person_logic_fixture(tmp_path: Path):
    patients = tmp_path / "patients.csv"
    conditions = tmp_path / "conditions.csv"
    patients.write_text(
        "Id,BIRTHDATE,DEATHDATE,GENDER,STATE\n"
        "p1,1940-01-01,,F,Massachusetts\n"
        "p2,1952-12-31,,M,Massachusetts\n"
        "p3,1940-01-01,2017-06-01,F,Massachusetts\n"
        "p4,1940-01-01,,F,Texas\n"
        "p5,1953-01-01,,F,Massachusetts\n",
        encoding="utf-8",
    )
    conditions.write_text(
        "START,STOP,PATIENT,CODE,DESCRIPTION\n"
        "2016-01-01,,p1,44054006,Diabetes mellitus type 2 (disorder)\n"
        "2010-01-01,2016-12-31,p2,44054006,Diabetes mellitus type 2 (disorder)\n"
        "2016-01-01,,p1,59621000,Essential hypertension (disorder)\n"
        "2016-01-01,,p2,59621000,Essential hypertension (disorder)\n"
        "2016-01-01,,p3,59621000,Essential hypertension (disorder)\n",
        encoding="utf-8",
    )
    counts = count_synthea(patients, conditions)
    assert counts.patients == 2
    assert counts.female == 1
    assert counts.male == 1
    assert counts.by_condition["Diabetes"] == 1
    assert counts.by_condition["Hypertension"] == 2
    report = build_report(
        [("Diabetes", Decimal("0.25")), ("Hypertension", Decimal("0.50"))],
        counts,
    )
    by_name = {row["condition"]: row for row in report["conditions"]}
    assert by_name["Diabetes"]["synthea_prevalence_display"] == "50.00%"
    assert by_name["Diabetes"]["signed_error_pp_display"] == "+25.00"
    assert by_name["Hypertension"]["synthea_prevalence_display"] == "100.00%"
    assert by_name["Hypertension"]["absolute_error_pp_display"] == "50.00"
    assert report["summary"]["mean_absolute_error_pp_display"] == "37.50"
    assert report["summary"]["largest_gap"]["condition"] == "Hypertension"
    assert finding_headline(report) == "Hypertension is 50.00 points higher than 2017 Medicare."
    assert "2 living Massachusetts patients" in finding_sentence(report, counts.patients)


def test_cms_slice_reads_massachusetts_65_plus(tmp_path: Path):
    path = tmp_path / "cms.csv"
    header = (
        "Bene_Geo_Lvl,Bene_Geo_Desc,Bene_Geo_Cd,Bene_Age_Lvl,Bene_Demo_Lvl,"
        "Bene_Demo_Desc,Bene_Cond,Prvlnc\n"
    )
    lines = [header.strip()]
    for name in CMS_CONDITIONS:
        lines.append(f"National,National,,65+,All,All,{name},0.1000")
        lines.append(f"State,Massachusetts,25,65+,All,All,{name},0.2000")
        lines.append(f"State,Massachusetts,25,<65,All,All,{name},0.3000")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    rows = load_cms_rows(path)
    assert len(rows) == 21
    assert dict(rows)["Hypertension"] == Decimal("0.2000")
    bad = tmp_path / "bad.csv"
    bad.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(InvalidInput):
        load_cms_rows(bad)


def test_published_measurement_matches_the_committed_counts():
    cms = load_cms_rows(ROOT / "data" / "fidelity" / "cms-massachusetts-65.csv")
    published = dict(cms)
    assert published["Hypertension"] == Decimal("0.6018")
    assert published["Diabetes"] == Decimal("0.2378")
    assert published["Autism Spectrum Disorders"] == Decimal("0.0005")
    payload = json.loads((ROOT / "demo" / "data" / "fidelity.json").read_text(encoding="utf-8"))
    counts = CohortCounts(
        patients=payload["cohort"]["patients"],
        female=payload["cohort"]["female"],
        male=payload["cohort"]["male"],
        other_sex=payload["cohort"]["other_sex"],
        by_condition={row["condition"]: row["synthea_patients"] for row in payload["conditions"]},
        codes={row["condition"]: set() for row in payload["conditions"]},
        unmatched={},
    )
    # code_count is not recomputed from the empty sets; compare the prevalence math only.
    fresh = build_report(cms, counts)
    assert fresh["summary"]["mean_absolute_error_pp_display"] == payload["summary"]["mean_absolute_error_pp_display"]
    assert fresh["summary"]["rmse_pp_display"] == payload["summary"]["rmse_pp_display"]
    assert fresh["summary"]["pearson_r_display"] == payload["summary"]["pearson_r_display"]
    assert fresh["summary"]["largest_gap"] == payload["summary"]["largest_gap"]
    for old, new in zip(payload["conditions"], fresh["conditions"]):
        assert old["condition"] == new["condition"]
        assert old["cms_prevalence"] == new["cms_prevalence"]
        assert old["synthea_patients"] == new["synthea_patients"]
        assert old["signed_error_pp_display"] == new["signed_error_pp_display"]
        assert old["absolute_error_pp_display"] == new["absolute_error_pp_display"]
    page = (ROOT / "demo" / "index.html").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert payload["summary"]["headline"] in page
    assert payload["summary"]["headline"] in readme
    assert payload["summary"]["mean_absolute_error_pp_display"] in readme
    assert "236,124" in (ROOT / "docs" / "data-sources.md").read_text(encoding="utf-8")
