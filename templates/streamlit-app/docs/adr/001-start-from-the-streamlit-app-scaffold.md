# 1. Start from the team's streamlit-app scaffold

## Status

accepted

## Context

{{name}} was made with `miki new` on {{date}}.

{{purpose}}

## Decision

It starts from the team's `streamlit-app` scaffold: a Streamlit dashboard in `app.py`, whose numbers come from plain functions in `src/` that are tested without Streamlit. uv manages it, pytest and ruff check it, and GitLab's CI runs both on every push (`.gitlab-ci.yml`). Streamlit runs the dashboard.

## Consequences

Every project made from this scaffold has the same layout and the same checks, so a teammate knows where things are. A change to the scaffold reaches new projects only.
