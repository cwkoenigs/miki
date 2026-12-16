# What one line of code shows

A line of code that shows, with no judgment, that a project uses a platform, a service or another repo.
`miki index` looks for each one in a project's code and configuration, not in its docs, and asks about a
thing found this way before the judge reads anything. The judge then reads only what this list does not
settle. Each item in code font is looked for as it is written, as a whole word, with `'` read as `"`.

Add a line, or an item to a line, when the judge misses a thing that one line of code would have shown.
Write the name as the judge and the projects write it.

## Evidence

- Snowflake — `snowflake.connector`, `snowflake.snowpark`, `snowflake.sqlalchemy`, `snowflake-connector-python`, `snowflake-snowpark-python`
- Amazon S3 — `client("s3")`, `resource("s3")`, `import s3fs`, `"s3://`
- PostgreSQL — `import psycopg`, `import psycopg2`, `import asyncpg`, `postgresql://`, `postgres://`
- Redis — `import redis`, `redis.Redis(`, `redis://`
- BigQuery — `from google.cloud import bigquery`, `bigquery.Client(`
- DuckDB — `import duckdb`
- Slack — `import slack_sdk`, `from slack_sdk`, `import slack_bolt`, `from slack_bolt`, `hooks.slack.com`
- MLflow — `import mlflow`
- Streamlit — `import streamlit`
- Airflow — `import airflow`, `from airflow`
- Kafka — `import kafka`, `from kafka`, `import confluent_kafka`, `from confluent_kafka`
- Sentry — `import sentry_sdk`
- Stripe — `import stripe`
- Twilio — `from twilio`, `import twilio`
- the OpenAI API — `import openai`, `from openai`
