import anthropic
import pandas as pd
import re
from agent.guardrails import TABLE_REF, ALLOWED_TABLES, UnsafeSQLError
from agent.runner import open_readonly, run_query

MODEL = "claude-haiku-5-5"

SCHEMA = """
Table bank_quarterly_metrics: one row per bank per quarter.
  CERT (int), NAME (text), REPDTE (date),
  ASSET, DEP, LNLSNET, EQ (thousands of dollars),
  loan_to_deposit (percent), equity_to_assets (percent),
  ROA, ROE, RBCRWAJ, RBC1AAJ (percent, from FDIC).

Table bank_trend: quarter-over-quarter change per bank.
  CERT, NAME, REPDTE, and <metric>_change for loan_to_deposit,
  equity_to_assets, ROA, ROE, RBCRWAJ, RBC1AAJ.
  The first quarter for each bank has null changes.

Banks in the data (filter by CERT when you can, otherwise use the exact NAME):
- CERT 628: JPMORGAN CHASE BANK NA
- CERT 3510: BANK OF AMERICA NA
- CERT 3511: WELLS FARGO BANK NA
- CERT 6548: U S BANK NATIONAL ASSN
- CERT 6384: PNC BANK NATIONAL ASSN
- CERT 9846: TRUIST BANK
- CERT 57957: CITIZENS BANK NATIONAL ASSN
- CERT 6672: FIFTH THIRD BANK NA
"""

SYSTEM = f"""You translate questions about US bank data into one DuckDB SQL query.

{SCHEMA}

Rules:
- Reply with only the SQL, no explanation, no markdown fences.
- Use only SELECT. Read only the two tables above.
- If the question cannot be answered from these tables, reply with exactly: CANNOT_ANSWER
"""


def ask(question: str, client: anthropic.Anthropic | None = None, con=None) -> dict:
    client = client or anthropic.Anthropic()
    con = con or open_readonly()

    msg = client.messages.create(
        model=MODEL,
        max_tokens=1000,
        system=SYSTEM,
        messages=[{"role": "user", "content": question}],
    )
    text_blocks = [b.text for b in msg.content if b.type == "text"]
    if not text_blocks:
        return {"answer": "The model returned no SQL.", "sql": None, "rows": None}
    sql = _clean_sql(text_blocks[0])

    if sql == "CANNOT_ANSWER":
        return {"answer": "I can't answer that from this data.", "sql": None, "rows": None}

    try:
        rows = run_query(sql, con)
    except UnsafeSQLError as e:
        return {"answer": f"I can't run that query: {e}", "sql": sql, "rows": None}
    except Exception as e:
        return {"answer": "The query failed to run.", "sql": sql, "rows": None, "error": str(e)}

    return {
        "answer": f"{len(rows)} row(s) from {', '.join(_tables_used(sql))}.",
        "sql": sql,
        "rows": rows,
    }


def _tables_used(sql: str) -> list[str]:
    referenced = {t.lower() for t in TABLE_REF.findall(sql)}
    return sorted(referenced & ALLOWED_TABLES)

def _clean_sql(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text
        text = text.rsplit("```", 1)[0]
    return text.strip()