# bank-call-report-agent

A data pipeline and question-answering app over public FDIC Call Report data for eight large US banks, built in Python.

## What it does

- Ingests quarterly Call Report financials from the FDIC BankFind API into a local lakehouse: raw JSON (bronze), typed rows (silver), and analytics tables (gold).
- Runs data quality checks before silver is written, and fails the run on violation.
- Serves a Streamlit app with a bank comparison chart, a quarterly ranking, and an eval results view.
- Includes an LLM agent that answers plain-English questions by generating read-only SQL, runs it against the gold tables, and shows the SQL and rows. The live agent is off by default to control cost.

## Architecture

```
FDIC BankFind API -> ingestion/ -> bronze (raw JSON) -> transform/ -> silver (typed) -> gold (analytics) -> Streamlit app and agent
```

- **Ingestion (`ingestion/`):** Calls the FDIC API and writes one raw file per bank per quarter. Reruns fetch only what's missing. This is the only package that talks to the outside world.
- **Transformation (`transform/`):** Selects fields, casts types, runs quality checks, and builds silver and gold. Reads local files only.
- **Agent (`agent/`):** Sends the question and a schema description to Claude Haiku, validates the returned SQL, and runs it on DuckDB views over the gold parquet files.
- **App (`app/`):** Streamlit interface over the gold tables.
- **Evals (`evals/`):** 20 questions with expected answers computed from the gold data, not from the model.

## Design decisions

- **Raw data is kept.** Bronze stores the unmodified API response, so transformations can be rebuilt without re-fetching.
- **Ingestion and transformation are separate.** Each step only does one job.
- **Expected answers come from the data, not the model.** The eval computes each correct answer directly from the gold parquet, so the model never grades itself.
- **SQL is validated before it runs.** The validator accepts only a single SELECT against an allowlisted table, strips comments, and caps rows at 100. The DuckDB tables are views over parquet files, so there's no writable table to change.
- **Cached examples by default.** The public app shows verified example answers, so visitors don't trigger LLM calls. The live agent sits behind an environment flag.
- **Data quality as code.** Checks cover duplicate keys, required fields, the balance sheet tying out within 0.1 percent, and plausible ROA and ROE ranges. Each has unit tests.

## Evaluation

The eval runs 20 questions: lookups, rankings, a change question, and two that the agent should refuse. Across six runs, the agent scored between 18 and 20 of 20, about 95 percent overall.

Known misses:
- **Bank name matching.** The agent sometimes guesses a name fragment that doesn't match the stored name, for example "U.S. Bank" against "U S BANK NATIONAL ASSN."
- **Ranking questions.** The agent occasionally orders by a different column or misses a near-tie.

The eval reports pass or fail for each question, along with the returned rows and SQL, in `evals/results.json`. Run it with `python3 -m evals.run_evals`.

## Running locally

Requires Python 3.12.

```bash
pip3 install -r requirements.txt

# Optional: identify yourself to the FDIC API
export FDIC_USER_AGENT="your-name your-email"

# 1. Ingest: load bronze data for the configured banks and quarters
python3 -m ingestion.fdic

# 2. Transform: build silver with quality checks, then gold
python3 -m transform.silver
python3 -m transform.gold

# 3. Run the app
streamlit run app/streamlit_app.py

# Optional: run the agent eval (requires an Anthropic API key)
python3 -m evals.run_evals

# Run tests
python3 -m pytest tests/ -v
```

To use the live agent locally, set `ANTHROPIC_API_KEY` in a `.env` file and `ALLOW_LIVE_AGENT=1`. The agent needs a key and costs a small amount per question.

## Data source

FDIC BankFind API, Call Report financials (`/financials` endpoint). Public data, no proprietary information.

## Deployment

Live demo: https://bank-call-report-agent-adam-cohen-2000.streamlit.app/

Deployed on Streamlit Community Cloud from the `main` branch. The public demo shows the Explore tab, the cached example answers, and the eval results. The live agent is switched off in the public deployment, so visitors don't trigger API calls. To run the live agent locally, see "Running locally."