# 1. One home for each fact

## Status

accepted

## Context

The team kept the same facts in several places: a project's README, a canon of standards, a wiki, people's
heads. Each copy drifted from the others, and nobody could say which was right.

## Decision

A fact is written once, where the work is: in the project's own `docs/`. Everything after that is a copy
made by plain code, or a judgment that something checks. Each file has one writer and says so: the
project's agent writes the project's record, miki writes the copies and the lists, the wiki's agent writes
the topic pages, and people write the tools list and the templates.

## Consequences

A wrong fact is fixed in one place and the copies follow on the next `miki sync`. The wiki never holds a
fact its projects do not. The price is that a project with no record shows nothing in the wiki.
