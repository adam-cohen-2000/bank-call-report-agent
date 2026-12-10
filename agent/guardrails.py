import re

ALLOWED_TABLES = {"bank_quarterly_metrics", "bank_trend"}
MAX_ROWS = 100

# Words that must never appear in agent SQL, even inside a SELECT.
FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|attach|detach|copy|pragma|"
    r"install|load|call|grant|revoke|truncate|replace|export|import)\b",
    re.IGNORECASE,
)

# Table names following FROM or JOIN.
TABLE_REF = re.compile(r"\b(?:from|join)\s+([A-Za-z_][A-Za-z0-9_]*)", re.IGNORECASE)


class UnsafeSQLError(ValueError):
    pass


def validate_sql(sql: str) -> str:
    """Return a safe version of the SQL, or raise UnsafeSQLError.

    Rules:
    - Exactly one statement.
    - Must start with SELECT.
    - No forbidden keywords anywhere.
    - Every table referenced in FROM or JOIN must be on the allowlist.
    - A LIMIT is enforced at MAX_ROWS.
    """
    cleaned = sql.strip().rstrip(";").strip()

    if ";" in cleaned:
        raise UnsafeSQLError("multiple statements are not allowed")
    if "--" in cleaned or "/*" in cleaned:
        raise UnsafeSQLError("SQL comments are not allowed")
    if not re.match(r"^select\b", cleaned, re.IGNORECASE):
        raise UnsafeSQLError("only SELECT statements are allowed")
    if FORBIDDEN.search(cleaned):
        raise UnsafeSQLError("statement contains a forbidden keyword")

    tables = {t.lower() for t in TABLE_REF.findall(cleaned)}
    if not tables:
        raise UnsafeSQLError("query must read from an allowed table")
    disallowed = tables - ALLOWED_TABLES
    if disallowed:
        raise UnsafeSQLError(f"tables not allowed: {sorted(disallowed)}")

    return _enforce_limit(cleaned)


def _enforce_limit(sql: str) -> str:
    """Append a LIMIT if missing, or lower an existing one to MAX_ROWS."""
    match = re.search(r"\blimit\s+(\d+)\s*$", sql, re.IGNORECASE)
    if match:
        if int(match.group(1)) > MAX_ROWS:
            return sql[: match.start()] + f"LIMIT {MAX_ROWS}"
        return sql
    return f"{sql} LIMIT {MAX_ROWS}"