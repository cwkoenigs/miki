# 21. What the projects decided is compared

## Status

accepted

## Context

Each project records its decisions, and each was compared only with itself. A practice one project settled well
was decided again, another way, in the next, and nobody saw it. Team Knowledge, the tool miki takes over from,
had such a check, with standards, clauses and proposals of its own beside the projects' decisions.

## Decision

`miki drift MAIN` finds where the wiki's projects decided the same question differently, by a program of its own,
`drift.py`, behind the contract in DESIGN.md. A model with no tools lists what each decision chose, puts the
ones that answer the same question together, and judges each two of them from different projects. Plain code
looks up the words of every decision, and plain code alone says who drifts:

- Where the `team` project has decided, a project that chose otherwise drifts. A team decision is an ADR like any
  other, so there is no second kind of rule to keep.
- Where it has not, a project drifts from what more than half of at least three projects chose.
- Two projects that differ are shown, and neither is said to drift.

A project that has its reason says so in a decision of its own, with the line `Exception to: team/ADR-NNN`. The
reason lives where the choice was made, and the check reads it there. There is nothing to accept in the wiki.

A decision marked superseded, rejected or proposed is not what a project does, and is not compared. A folder with
another name for decisions, such as `docs/decisions/`, is read as well: this check only reads.

## Consequences

A second run on the same decisions asks nothing. What was read and judged is kept in the wiki's `drift.json`, and a
run that lost a request says so and is not a pass. Two verdicts that do not fit together, such as A is B, B is C
and A is not C, name nobody: the question is shown as decided differently. The model may miss a question two
projects put in very different words. It is a command of its own: `miki ingest` does not run it or wait for it.
