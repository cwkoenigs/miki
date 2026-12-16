# 8. The agent is Claude Code or Cortex Code, with one request

## Status

accepted

## Context

At home the agent is Claude Code; at work it is Cortex Code. miki must run with either, and an agent with a
shell can do anything.

## Decision

miki starts the agent with one request, in the repo's own folder, allowed only to find, read and write
files: `claude -p` or `cortex exec`, the first one installed, or `MIKI_AGENT` to choose. Four requests
exist: `Describe.` and `Settle.` in a project, `Ingest.` and `Repair.` in the wiki. The rules are in the
repo's `AGENTS.md`. The agent finished if it exits clean and the file it was asked about is there.

## Consequences

The same miki runs at home and at work. An agent cannot run commands, push or commit: miki commits what it
wrote, and only after a check. `cortex exec` needs a work account; a personal account refuses it.
