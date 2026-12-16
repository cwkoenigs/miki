# 14. What is checked is what is committed

## Status

accepted

## Context

A third outside review, Codex on GPT-6.3-Astra on 2026-12-15, ran each check of ADRs 012 and 013 on its
failure paths, and most of all on a failure followed by a retry. It found that what a check passed was
not always what a commit held: a settle that left a flag open still committed, a failed agent's answers
waited in the folder for the next run to accept, a page a person fixed without committing let the wrong
committed page be published, a refused commit left its files staged, a list of pages named a draft, and a
log line kept text read before the file changed back. It also found writes that could leave the repo: a
project placed inside the wiki that sync would remove, and a folder that is a link.

## Decision

- A settle commits nothing while any flag is left open, and an agent that fails or writes where it may
  not has every file it changed put back, in its repo and in the project's wiki, so a retry starts clean.
- An ingest starts only when the wiki has no changes of a person's own in `wiki/` or its rules, rewrites
  miki's own pages before each check, and publishes only when what it checked is what it committed. A
  commit git refuses leaves nothing staged.
- A fact a page stated stays owed while its source states it, across failed repairs, until a page has it
  again.
- A commit of miki's names only files, never patterns, and its list of pages names only committed pages.
  A line's text reaches the log only when the last commit holds that very line.
- miki never writes through a link, in the file or in a folder above it in the repo, never touches a git
  repo in `raw/`, and refuses a project inside its wiki or around it. A wiki is the top of a git repo with
  a `miki.json` miki can read, and an agent runs only at the top of one.
- A thing is written one way: `miki index` asks for the team's name when a `## Uses` entry names it only
  by another, and certain use is settled only by its own name, or by a reason that names its file exactly.
- Each of these has a test, in `ThirdReview`, that fails on the code before it.

## Consequences

A run that fails changes nothing, so running it again is always safe. A person who edits the wiki by hand
commits before the next ingest, which says so.
