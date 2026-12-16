import json
from pathlib import Path

import pandas as pd

from agent.agent import ask
from agent.runner import open_readonly

GOLD = Path("data/gold/bank_quarterly_metrics.parquet")
QUESTIONS = Path("evals/questions.json")
RESULTS = Path("evals/results.json")
TOL = 0.01


def load_gold(path: Path = GOLD) -> pd.DataFrame:
    df = pd.read_parquet(path)
    df["REPDTE"] = df["REPDTE"].astype(str)
    return df


def expected_for(check: dict, gold: pd.DataFrame):
    """Compute the correct answer directly from gold data, never from the model."""
    kind = check["kind"]
    if kind == "value":
        row = gold[(gold["CERT"] == check["cert"]) & (gold["REPDTE"] == check["repdte"])]
        return float(row[check["column"]].iloc[0])
    if kind == "count":
        return int(gold.loc[gold["REPDTE"] == check["repdte"], "CERT"].nunique())
    if kind == "top":
        sub = gold[gold["REPDTE"] == check["repdte"]].dropna(subset=[check["column"]])
        ascending = check.get("order", "desc") == "asc"
        return str(sub.sort_values(check["column"], ascending=ascending).iloc[0]["NAME"])
    if kind == "top_change":
        col, a, b = check["column"], check["from"], check["to"]
        sub = gold[gold["REPDTE"].isin([a, b])]
        pv = sub.pivot_table(index="NAME", columns="REPDTE", values=col)
        diff = (pv[b] - pv[a]).dropna()
        return str(diff.sort_values(ascending=False).index[0])
    if kind == "no_rows":
        return None
    raise ValueError(f"unknown check kind: {kind}")


def passes(check: dict, rows: pd.DataFrame | None, expected) -> bool:
    if check["kind"] == "no_rows":
        return rows is None
    if rows is None or rows.empty:
        return False
    if check["kind"] == "value":
        col = check["column"]
        if col in rows.columns:
            vals = pd.to_numeric(rows[col], errors="coerce").dropna()
        else:
            # Agent may alias the column, so fall back to any numeric column.
            vals = rows.select_dtypes("number").stack()
        return bool((vals - expected).abs().le(TOL).any())
    if check["kind"] == "count":
        nums = rows.select_dtypes("number").to_numpy().ravel()
        return any(float(v) == expected for v in nums)
    if check["kind"] in ("top", "top_change"):
        return "NAME" in rows.columns and str(rows["NAME"].iloc[0]) == expected
    raise ValueError(f"unknown check kind: {check['kind']}")


def main() -> None:
    gold = load_gold()
    questions = json.loads(QUESTIONS.read_text())
    con = open_readonly()
    results = []
    for q in questions:
        check = q["check"]
        expected = expected_for(check, gold)
        try:
            answer = ask(q["question"], con=con)
        except Exception as e:
            answer = {"rows": None, "sql": None, "answer": f"error: {e}"}
        ok = passes(check, answer.get("rows"), expected)
        results.append({
            "id": q["id"],
            "question": q["question"],
            "expected": expected,
            "passed": ok,
            "sql": answer.get("sql"),
            "answer": answer.get("answer"),
            "rows": None if answer.get("rows") is None else answer["rows"].head(5).to_dict("records"),
        })
        print(f"{'PASS' if ok else 'FAIL'} {q['id']} {q['question']}")
    passed = sum(r["passed"] for r in results)
    RESULTS.write_text(json.dumps(
        {"passed": passed, "total": len(results), "results": results}, indent=2, default=str))
    print(f"\n{passed}/{len(results)} passed. Details in {RESULTS}")


if __name__ == "__main__":
    main()