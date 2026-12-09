# bank-call-report-agent

A data pipeline and question-answering app over public FFIEC Call Report data for US banks, built on Azure.

## What it does

- Ingests quarterly Call Report bulk data into an ADLS Gen2 lakehouse (bronze, silver, gold).
- Runs data quality checks on every load and tests them with pytest.
- Serves a Streamlit app with a structured query UI for bank, metric, and quarter lookups.
- Includes an LLM agent that answers natural-language questions by generating read-only SQL, with citations. It is off by default to control cost.

## Architecture

FFIEC bulk data -> ADLS Gen2 bronze -> silver (standardized, one row per bank-quarter) -> gold (analytics tables) -> Streamlit app

- **Ingestion:** Python, idempotent reruns, partitioned by reporting quarter.
- **Transformation:** MDRM code mapping, type standardization, and data quality checks.
- **Serving:** Structured queries run parameterized SQL. The agent is optional and reads only from an allowlisted set of gold tables.
- **Infrastructure:** [Bicep / Terraform], deployed through GitHub Actions.

## Design decisions

- **Cached agent answers by default.** The app ships with evaluated example questions and their answers, so visitors don't trigger LLM calls. The live agent sits behind a feature flag with a hard monthly spend cap.
- **Read-only access.** The app's database credential can read gold tables only. SQL from the agent is parsed and checked against an allowlist before execution, with row limits.
- **Data quality as code.** Checks run in the pipeline and fail the load on violation, rather than silently passing bad data through.

## Evaluation

[X] of [20] eval questions answered correctly. Results and the eval set are in `/evals`.

## Running locally

```bash
# setup and run commands to be added
```

## Data source

FFIEC Central Data Repository, Call Report bulk data. Public data, no proprietary information.

## Demo

[Link to recording]