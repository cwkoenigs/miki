# 1. Start from the team's analysis scaffold

## Status

accepted

## Context

{{name}} was made with `miki new` on {{date}}.

{{purpose}}

## Decision

It starts from the team's `analysis` scaffold: a report built from rows by plain functions in `src/`, written under `reports/` and committed. uv manages it, pytest and ruff check it, and GitLab's CI runs both on every push (`.gitlab-ci.yml`).

## Consequences

Every project made from this scaffold has the same layout and the same checks, so a teammate knows where things are. A change to the scaffold reaches new projects only.
