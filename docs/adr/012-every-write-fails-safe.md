# 12. Every write fails safe

## Status

accepted

## Context

The first clean proof showed the design working when every step behaved. An outside review, Codex on
GPT-6.3-Astra on 2026-12-15, then found the ways a step could misbehave and still be reported as done: an
agent that changed the sources its own pages are checked against, a commit git refused that miki called
done, text never committed that reached the wiki's log, a project named `docs` that would replace the
wiki's own documents, and a wrong answer under `## Not used` that nothing checked again.

## Decision

- An agent may change only the files its request is about: a project's agent its home page, status page,
  log and decisions; the wiki's agent `wiki/`. miki compares every file before and after the call, by
  content, and commits nothing when the agent changed any other file. What it changed in `raw/` is copied
  again from the projects.
- miki commits only the files the agent changed, and none that had changes of a person's own.
- When git refuses an add or a commit, miki stops and says so.
- Only what a project has committed travels: the copy in `raw/`, the list of pages, and a line kept in
  `flags.jsonl`, which comes only from a file with nothing uncommitted.
- A line `evidence.md` lists is settled only under `## Uses`, or under `## Not used` with a reason that
  says where it is.
- `miki add` refuses a folder that is not a git repo, a project named `docs`, and a second project with a
  name the wiki has. `miki new` refuses a Python project whose name cannot be a package.
- Each of these has a test that fails without it.

## Consequences

A step that goes wrong is said, and leaves nothing committed that a check did not pass. A person may have
to commit by hand what an agent wrote beside their own changes.
