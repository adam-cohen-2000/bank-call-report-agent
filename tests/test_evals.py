import pandas as pd
import pytest

from evals.run_evals import expected_for, passes


@pytest.fixture
def gold():
    return pd.DataFrame([
        {"CERT": 628, "NAME": "BANK A", "REPDTE": "2026-06-30", "ROA": 1.0, "loan_to_deposit": 50.0},
        {"CERT": 628, "NAME": "BANK A", "REPDTE": "2026-09-30", "ROA": 1.5, "loan_to_deposit": 55.0},
        {"CERT": 3510, "NAME": "BANK B", "REPDTE": "2026-06-30", "ROA": 2.0, "loan_to_deposit": 60.0},
        {"CERT": 3510, "NAME": "BANK B", "REPDTE": "2026-09-30", "ROA": 1.2, "loan_to_deposit": 58.0},
    ])


def test_expected_value(gold):
    assert expected_for({"kind": "value", "cert": 628, "repdte": "2026-09-30", "column": "ROA"}, gold) == 1.5


def test_expected_count(gold):
    assert expected_for({"kind": "count", "repdte": "2026-09-30"}, gold) == 2


def test_expected_top_desc(gold):
    check = {"kind": "top", "repdte": "2026-09-30", "column": "ROA", "order": "desc"}
    assert expected_for(check, gold) == "BANK A"


def test_expected_top_asc(gold):
    check = {"kind": "top", "repdte": "2026-06-30", "column": "ROA", "order": "asc"}
    assert expected_for(check, gold) == "BANK A"


def test_expected_top_change(gold):
    check = {"kind": "top_change", "column": "loan_to_deposit", "from": "2026-06-30", "to": "2026-09-30"}
    assert expected_for(check, gold) == "BANK A"


def test_value_passes_within_tolerance():
    rows = pd.DataFrame([{"ROA": 1.505}])
    assert passes({"kind": "value", "column": "ROA"}, rows, 1.5)


def test_value_fails_outside_tolerance():
    rows = pd.DataFrame([{"ROA": 1.2}])
    assert not passes({"kind": "value", "column": "ROA"}, rows, 1.5)


def test_top_passes_when_first_row_matches():
    rows = pd.DataFrame([{"NAME": "BANK A", "ROA": 1.5}, {"NAME": "BANK B", "ROA": 1.2}])
    assert passes({"kind": "top"}, rows, "BANK A")


def test_top_fails_when_first_row_differs():
    rows = pd.DataFrame([{"NAME": "BANK B", "ROA": 1.2}, {"NAME": "BANK A", "ROA": 1.5}])
    assert not passes({"kind": "top"}, rows, "BANK A")


def test_no_rows_passes_only_when_no_rows_returned():
    assert passes({"kind": "no_rows"}, None, None)
    assert not passes({"kind": "no_rows"}, pd.DataFrame([{"ROA": 1.0}]), None)


def test_empty_result_fails_answerable_check():
    assert not passes({"kind": "value"}, pd.DataFrame(), 1.5)

def test_value_fails_when_wrong_column_matches():
    rows = pd.DataFrame([{"ROE": 1.5, "ROA": 1.2}])
    assert not passes({"kind": "value", "column": "ROA"}, rows, 1.5)

def test_value_accepts_aliased_column_with_right_value():
    rows = pd.DataFrame([{"tier1_capital_ratio_pct": 9.888}])
    assert passes({"kind": "value", "column": "RBC1AAJ"}, rows, 9.888273710291665)


def test_value_rejects_wrong_value_even_with_alias():
    rows = pd.DataFrame([{"tier1_capital_ratio_pct": 1.2}])
    assert not passes({"kind": "value", "column": "RBC1AAJ"}, rows, 9.888273710291665)