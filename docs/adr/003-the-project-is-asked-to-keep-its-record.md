# 3. The project is asked to keep its record

## Status

accepted

## Context

On 2026-12-12 four ways to keep a project's record were tested on sample projects: `ask`, `declare`,
`enforce` and `derive`. `ask` got every project-side measure right and is the simplest: instructions only.

## Decision

miki writes one block into each project's `AGENTS.md`. It says what to keep: `docs/wiki.md` with
`## Uses` and `## Not used`, `docs/status.md`, `docs/log.md`, `docs/notes/` and `docs/adr/`. The project's
own agent, Claude Code or Cortex Code, keeps it as part of each change. miki checks it; it does not write
it.

## Consequences

No extra program runs in the project. A record is only as good as the agent that keeps it, so every part
of it that can be checked is checked (see 004 to 007).
