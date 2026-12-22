# 21. What the projects decided is compared

## Status

accepted

## Context

Each project records its decisions, and each was compared only with itself. A practice one project settled well
was decided again, another way, in the next, and nobody saw it. Team Knowledge, the tool miki takes over from,
had such a check, with standards, clauses and proposals of its own beside the projects' decisions.

## Decision

`miki drift MAIN` finds where the wiki's projects decided the same question differently, by a program of its own,
`drift.py`, behind the contract in DESIGN.md.

The questions are not the model's to choose. The wiki's `practices.md` lists what every project has to settle, such as
where secrets are kept, and the team keeps that list. Each standing team decision is a question of its own as well. A
model with no tools says which of them each decision record answers, and sorts the answers to one question into those
that chose the same and those that did not. Plain code looks up the words of every answer, and plain code alone says
who drifts:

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
and A is not C, name nobody: the question is shown as decided differently.

In the first version the model found the shared questions itself. On five real projects it chose others each time: a
difference one run found, the next two missed, and asking three times over did not mend it. A list asks every record
the same thing every time. Its cost is that a practice nobody put on the list is not compared.

Each question asks one thing. Asked where secrets are kept and how they are handed over, one run answered the first
half, found the projects alike and passed over the second.

The majority is counted for two projects as well as for two answers. Replies that all said two projects differ pointed
to different records for it, and counting by record alone lost what they agreed on. Two runs from nothing still differ
at the edges: a finding is a reason to open the two decisions, not a ruling.

A changed list, or a new team decision, has every record read again. It is a command of its own: `miki ingest` does not run it or wait for it.
