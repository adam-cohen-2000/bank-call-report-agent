import pytest

from agent.guardrails import MAX_ROWS, UnsafeSQLError, validate_sql


def test_simple_select_passes_and_gets_limit():
    sql = validate_sql("SELECT NAME, loan_to_deposit FROM bank_quarterly_metrics")
    assert sql.endswith(f"LIMIT {MAX_ROWS}")


def test_trailing_semicolon_is_allowed():
    validate_sql("SELECT * FROM bank_trend;")


def test_join_to_allowed_tables_passes():
    validate_sql(
        "SELECT m.NAME FROM bank_quarterly_metrics m "
        "JOIN bank_trend t ON m.CERT = t.CERT"
    )


def test_large_limit_is_lowered():
    sql = validate_sql("SELECT * FROM bank_trend LIMIT 50000")
    assert sql.endswith(f"LIMIT {MAX_ROWS}")


def test_small_limit_is_kept():
    sql = validate_sql("SELECT * FROM bank_trend LIMIT 5")
    assert sql.endswith("LIMIT 5")


@pytest.mark.parametrize("sql", [
    "DROP TABLE bank_trend",
    "DELETE FROM bank_trend",
    "UPDATE bank_trend SET NAME = 'x'",
    "INSERT INTO bank_trend VALUES (1)",
    "CREATE TABLE evil AS SELECT 1",
    "COPY bank_trend TO '/tmp/out.csv'",
    "SELECT * FROM bank_trend; DROP TABLE bank_trend",
    "SELECT 1 FROM bank_trend -- hide the rest",
    "SELECT * FROM bank_trend /* hide */",
    "SELECT * FROM read_csv('/etc/passwd')",
    "PRAGMA database_list",
    "ATTACH 'other.db' AS other",
])
def test_destructive_or_escaping_sql_is_rejected(sql):
    with pytest.raises(UnsafeSQLError):
        validate_sql(sql)


def test_table_outside_allowlist_is_rejected():
    with pytest.raises(UnsafeSQLError, match="not allowed"):
        validate_sql("SELECT * FROM bank_deposits_raw")


def test_join_to_disallowed_table_is_rejected():
    with pytest.raises(UnsafeSQLError, match="not allowed"):
        validate_sql(
            "SELECT * FROM bank_trend t JOIN secret_table s ON t.CERT = s.CERT"
        )


def test_query_without_table_is_rejected():
    with pytest.raises(UnsafeSQLError):
        validate_sql("SELECT 1")