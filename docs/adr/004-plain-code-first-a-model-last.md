# 4. Plain code first, a model last

## Status

accepted

## Context

A model is slow, costs money and is sometimes wrong. Plain code is free and exact, but cannot read prose.

## Decision

Each step goes to the cheapest thing that can settle it, and hands on only what it cannot: plain code
copies, lists and compares; evidence.md names lines that show use for certain; the judge, a small trained
model, flags what is left; the project's agent settles a flag in one call; a person settles what nothing
else can. A model is started only for something new.

## Consequences

Running a command twice changes nothing and starts no model. Most checks cost nothing. The agent is asked
little, and what it writes is checked again before a commit.
