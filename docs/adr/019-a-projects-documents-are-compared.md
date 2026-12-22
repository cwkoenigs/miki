# 19. A project's documents are compared with each other

## Status

accepted

## Context

miki checks a project's record against its code, and the wiki against its sources. Nothing checked whether a
project's own documents agree. A wiki curated from two pages that disagree repeats one of them as true. Team
Knowledge, a separate tool with a wiki of its own, had such a check. Two wikis for one team is one too many.

## Decision

`miki compare PROJECT` finds where a project's committed documents disagree, by a program of its own,
`compare.py`, behind the contract in DESIGN.md. A model, Claude Code or Cortex Code, reads with no tools. It
finds and never writes: plain code looks up the words of every statement, and leaves out what is not there.
What plain code can tell it does not ask: a decision's status, and that a log is a record of its day. So is
a design handoff, any document in a folder named `design_handoff…`: it says what was asked for then, and the
product moves on. The cost is that one people still follow is not compared.

Two accepted decisions where the later one reverses the earlier are a disagreement. A decision says itself
that it was replaced: marking it superseded settles it.

What was read and judged is committed to the wiki. A document is read once and a pair is judged once, until
one changes. The project settles a finding in its own files; there is nothing to accept or reject in the wiki.

## Consequences

A second run on the same documents asks nothing. A run that lost a request says so and is not a pass. One
comparison misses some pairs, so three are pooled, and three more compare the decisions alone, which are few
among many statements in a large project. The judge is shown each line where one document names the other, as a
decision may say what replaced it far from what it decided. The first run of a large project takes minutes.
The saved cases in `tests/compare_cases.json` hold what it has to catch and what it has to leave alone.
It is a command of its own for now: `miki index`, `settle` and `ingest` do not run it or wait for it.
