# 13. Every check holds on every path

## Status

accepted

## Context

ADR 012 made each write fail safe. A second outside review, Codex on GPT-6.3-Astra on 2026-12-15, then
found checks that held on the usual path and not on another: a description `miki add` committed without
checking it against the code, a settle that committed what its own check had just rejected, a decision a
person had not yet committed that counted for one miki did commit, a passing mention under `## Uses` that
settled a certain line, a `## Not used` reason that named `tests/app.py` and so excused `app.py`, an ingest
that committed a person's draft in `wiki/`, a fact a page dropped that the next check forgot, and
`wiki/decisions.md` and `wiki/status.md`, which nothing checked.

## Decision

- What an agent writes is committed only when the check passes on it, every time: `miki add` checks the
  description against the code and fails when it does not pass, and `miki settle` commits nothing while
  a flag or a missing decision is left.
- A decision counts only when it is committed or is committed with the change: a draft a person has not
  committed authorises nothing.
- A line `evidence.md` lists is settled only by its own entry under `## Uses`, by `tools.md`, or by a
  `## Not used` reason that names its whole path or its folder.
- An agent that changes a file it may not has every such file put back as it was: the person's own text,
  the committed one, or nothing for a file it made.
- An ingest commits only what miki wrote and the pages the agent changed. When git refuses the commit,
  nothing is recorded as read. A page still wrong after the repair is committed and not published.
- `miki check` remembers what the wiki stated from each source and says when a page drops it, and checks
  miki's own pages: the decisions page against the ADRs, a part on the status page for each project, a
  page for each project, and the index's links to them.
- A line's text reaches `flags.jsonl` only from a file whose bytes are the last commit's, compared by content,
  so a file git is told not to watch cannot carry uncommitted text there.
- A name in `miki.json` or given to `miki add` or `miki new` is a plain name: never `docs` in any case,
  never a path. miki never writes through a link, and does nothing in a folder that is not a wiki.
- Each of these has a test, in `SecondReview`, that fails on the code before it.

## Consequences

The judge does not read a thing again once the agent settled it under `## Not used`: the agent's reason is
the answer, and the person reviews it in the diff. A settle can still empty a status page or change an
older decision, as those are files it may change; that too is in the diff it leaves. Both stay as they are,
by choice: a check on them would be a second judge of the same answer.
