# Settle

miki checked this project and found one or both of these. Settle each one, then stop.

**The judge flagged** things the code may use that `## Uses` on `docs/wiki.md` leaves out. A flag from
evidence.md is a line that names the thing exactly; a flag from the judge is often wrong. For each flag,
open the lines it gives, read the code around them, and decide from the code, not from the flag. Then
write the answer on `docs/wiki.md`:

- **The project depends on it.** Add a line under `## Uses`: `- Name — what for`. A thing on `## Uses` needs
  a decision that names it: when no decision in `docs/adr/` does, write one, `docs/adr/NNN-name.md` numbered
  after the last, as `docs/adr/000-template.md` shows, accepted, saying what it is for and what the code shows.
  When it is another of the team's repos, put what of it this project runs, reads or must agree with in
  brackets right after the name, in code font: `` - ds-next (`ds-next mcp`) — what for ``.
- **It is part of something already listed**, such as a command that belongs to a listed service. Name it
  on that thing's line under `## Uses`. Do not put it under `## Not used`: it is used. When the check found
  it for certain, in a line `evidence.md` lists, give it a line of its own instead, with its decision.
- **It is only named, or it is another thing with the same word.** Add a line under `## Not used`:
  `- Name — why it is named, and where`. Where is the file or its folder, such as `tests/`: a line evidence.md
  lists is settled under `## Not used` only when the reason names where it is. Start the heading below `## Uses` when the page has none.
- **It is used, but is not a platform, a service or a repo**, such as a library in one test. Put it under
  `## Not used` and say exactly that in the reason.
- **It is an everyday tool that nearly every repo names**, such as git, the language or its package
  manager, or **you cannot tell.** Leave it off both lists. Add one line for it to `docs/status.md`, as the
  Shared knowledge section of `AGENTS.md` says, with the lines the judge gave.

**The check found** a thing on `## Uses` that no decision in `docs/adr/` names. Write that decision,
`docs/adr/NNN-name.md` numbered after the last, as `docs/adr/000-template.md` shows: accepted, naming the
thing, what the project uses it for, as the code and the docs show it, and what else was considered when
that is known. When the code shows the project no longer uses it, take it off `## Uses` instead.

**The check found** a thing written two ways, a thing under both lists, or a thing under `## Not used`
with no reason: write it once, as the check says, with its reason.

Write each name as the flag gives it, so the check finds it. Both lists are what the judge learns from
next, so write what is true, never a line only to quiet the check. Keep the `## Pages` list as it is.
Add one line to `docs/log.md` for each thing you put on `## Uses` or take off it, and for each decision you
write. Change no file but `docs/wiki.md`, `docs/status.md`, `docs/log.md` and the decisions in `docs/adr/`,
and do not commit: miki commits what you wrote. A change to any other file means nothing is committed.
