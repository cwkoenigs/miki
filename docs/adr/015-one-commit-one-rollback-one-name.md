# 15. One commit, one rollback, one name

## Status

accepted

## Context

A fourth outside review, Codex on GPT-6.3-Astra on 2026-12-15, found 24 gaps left after ADRs 012 to
014. Two could remove work outside miki's own copy: a `raw/` that is a link to another repo, and a git
repo inside a copy. Others let a failed run look finished on the retry: a refused settle commit whose
answers the next settle took as settled, a failed repair whose pages blocked every later ingest, and a
description with no `## Uses` that passed when run again. Others let a commit hold what no check read: a
list of pages built from the working tree, an answer written inside that list, a decision folder that is a
link, a page git was told not to watch. And the same name was read three ways in three places.

## Decision

- **One candidate commit.** Settle and describe build the record as the commit would hold it: the last
  commit, with the files the agent changed. The list of pages is written from that, the whole check reads
  it, and only then is it committed, the home page with it. Anything found, or a flag left open, and
  nothing is committed: the answer is written for a person to finish or put back, and the next settle
  refuses until they do. No agent starts over a record file a person is changing.
- **One rollback boundary.** An ingest and its repair are one run: when either fails, or git refuses the
  commit, `wiki/` and the rules go back to the last commit, so the next ingest starts clean. An agent that
  fails or strays has every file it changed put back, an ignored file such as `.env` too, from a copy taken
  before it ran. The wiki to watch is passed to the agent, never guessed.
- **One name.** A thing is compared the same way everywhere: hyphens are spaces, and certain use is
  settled only by its own name and a reason that names its file exactly. A citation names a file whole, a
  number keeps its sign, and a file's name proves nothing.
- **Nothing outside.** miki never writes through a link anywhere between a file and the top of its repo,
  never removes a copy that holds a repo at any depth, and never makes or reads a project inside its wiki.
  A project git cannot read, or one inside another repo, has its copy put back as the wiki committed it.
- Each of these has a test in `FourthReview` that fails on the code before it, and checks the repos
  after the failure and after the retry.

## Consequences

A person who leaves a record file changed has to commit it or put it back before miki asks an agent for
anything. A settle whose answer the check rejects leaves that answer in the folder for the person to read;
it is not committed, and `git restore` and a new settle ask again.
