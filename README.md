# bank-call-report-agent

A data pipeline and question-answering app over public FDIC Call Report data for US banks, built on Azure.

## What it does

- Ingests quarterly Call Report financials from the FDIC BankFind API into an ADLS Gen2 lakehouse (bronze, silver, gold).
- Runs data quality checks on every load and tests them with pytest.
- Serves a Streamlit app with a structured query UI for bank, metric, and quarter lookups.
- Includes an LLM agent that answers natural-language questions by generating read-only SQL, with citations. It is off by default to control cost.

## Architecture

FDIC BankFind API -> `ingestion/` -> bronze (raw JSON, one folder per quarter) -> `transform/` -> silver (typed, one row per bank-quarter) -> gold (analytics tables) -> Streamlit app

- **Ingestion (`ingestion/`):** Calls the FDIC API and writes raw responses to bronze. Idempotent reruns, partitioned by report date. Only this package talks to the outside world.
- **Transformation (`transform/`):** Reads local files and writes clean ones. Type standardization, field selection, and data quality checks. Nothing here calls the API.
- **Serving:** Structured queries run parameterized SQL. The agent is optional and reads only from an allowlisted set of gold tables.
- **Infrastructure:** [Bicep / Terraform], deployed through GitHub Actions.

## Design decisions

- **Raw data is kept.** Bronze stores the unmodified API response, so transformations can be rebuilt without re-fetching.
- **Ingestion and transformation are separate.** Each can be deployed and scheduled on its own.
- **Cached agent answers by default.** The app ships with evaluated example questions and their answers, so visitors don't trigger LLM calls. The live agent sits behind a feature flag with a hard monthly spend cap.
- **Read-only access.** The app's database credential can read gold tables only. SQL from the agent is parsed and checked against an allowlist before execution, with row limits.
- **Data quality as code.** Checks run before silver is written and fail the run on violation, rather than silently passing bad data through.

## Evaluation

[X] of [20] eval questions answered correctly. Results and the eval set are in `/evals`.

## Running locally

Requires Python 3.12.

```bash
pip3 install -r requirements.txt

# Optional: identify yourself to the FDIC API
export FDIC_USER_AGENT="your-name your-email"

# 1. Ingest: load bronze data for the configured quarters and banks
python3 -m ingestion.fdic

# 2. Transform: build silver and run quality checks
python3 -m transform.silver

# Run tests
python3 -m pytest tests/ -v
```

## Data source

FDIC BankFind API (Call Report financials, `/financials` endpoint). Public data, no proprietary information.

## Demo

[Link to recording]