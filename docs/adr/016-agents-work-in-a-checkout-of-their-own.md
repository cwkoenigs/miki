# 16. Agents work in a checkout of their own

## Status

accepted

## Context

A fifth outside review, Codex on GPT-6.3-Astra on 2026-12-15, still found 24 gaps after ADR 015. Most had
one cause: the agent wrote in the person's own folder, and the check read that folder. So miki had to
tell the agent's change from the person's, keep copies to put back, freeze what it checked until the
commit, and undo a failed ingest file by file. Each of those was its own code, and each had a hole: a
large file not copied, a file a person made while the agent ran taken as the agent's, an ignored draft
removed by the undo, a nested repo removed with a copy, a page git ignores that the check read and the
commit left out, uncommitted code the check read and the commit did not hold.

## Decision

- **An agent works in miki's checkout of the repo**, a `git worktree` of the last commit in a folder of its
  own, never in the person's folder. The whole check reads that checkout, and miki commits there. The
  person's folder is then brought to that commit by a fast-forward, which git refuses when the branch moved
  or when a change of the person's own would be lost; then nothing changes there and miki says so.
- **A run that fails is thrown away whole**: the checkout is removed. Nothing is put back, because nothing
  of the person's was touched. The one repo still watched is the project's wiki, where an agent may change
  nothing; a change there is said and left as it is, and nothing is written (ADR 017).
- **What is checked is the commit**: the code as committed, the pages as committed, and every page the
  agent wrote; a page the wiki's `.gitignore` would drop is refused, as a file the commit would not hold. An ingest takes from the person's folder only
  the team's documents in `raw/docs/` and `flags.jsonl`, never a file git ignores.
- **When the check still fails after a settle**, the answer is written in the person's folder, not
  committed, for them to finish or put back, as before.
- **Only the record is committed or brought over**, whatever else the checkout holds: a hook that runs at
  checkout may write files there, and then nothing is written.
- **miki writes the log line** that says what a settle or a description did, so the record always has it,
  the answer handed over for a pull request too.
- **One check, one kind, one name**: describe, settle and `miki index` run the same whole check. A finding
  only a project can settle is known by its kind, never by its words. A name is compared without case,
  spaces, hyphens or dots, so Amazon S3, Amazon-S3 and AmazonS3 are one thing everywhere.
- **Smaller rules**: a number is whole (5 is not $5.75), a citation names a file whole, a file's name or a
  link states no fact, a page that is not UTF-8 is still read, an agent may not change the decision template
  or reuse a number, and a template may not hold a link or make `.git`.
- Each has a test in `FifthReview` that fails on the code before it, but one: a staged home page, which
  the code before already refused another way. The cases a sixth review found before its answer was cut
  off are in `SixthReview`.

## Consequences

Each agent run checks out the repo once, which costs a second on a large repo. A person who changes a file
an agent also changed, while it runs, keeps theirs, and the run is not brought over. An agent could still
write outside its checkout by a path it makes up; Claude Code and Cortex Code are started with file tools
only, and the wiki is watched, which is as far as plain code can hold it without a sandbox.
