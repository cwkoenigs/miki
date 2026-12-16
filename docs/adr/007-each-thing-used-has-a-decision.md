# 7. Each thing a project uses has a decision that names it

## Status

accepted

## Context

The same proof showed projects taking on Snowflake and Amazon S3 with no decision recorded: the wiki's
decisions page said "No project has recorded a decision yet". The Uses list said what a project uses, and
nothing said why it was chosen, or what replaced what.

## Decision

A thing goes on `## Uses` with the decision that chose it, in the same change: `docs/adr/NNN-name.md`,
proposed or accepted, naming the thing, what it is for and what else was considered. When the project
stops using it, it comes off `## Uses` and its decision is superseded. `miki index` checks, by plain code,
that each thing on `## Uses` is named by a decision that stands; `miki settle` asks the agent to write
any that is missing. Each scaffold starts the project with decision 001, the scaffold and what it brings.
The wiki's decisions page lists every decision of every project.

## Consequences

Every tool the team uses can be traced to the decision that chose it, across projects, from one page. A
decision that only mentions a thing, such as an option it turned down, also counts: the check reads names,
not meaning. Projects connected before this need one decision each for what they already use.
