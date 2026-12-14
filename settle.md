# Settle

The judge read this project's code and flagged things the code may use that `## Uses` on `docs/wiki.md`
leaves out. The judge is often wrong. For each flag, open the lines it gives, read the code around them,
and decide from the code, not from the flag. Then write the answer on `docs/wiki.md`:

- **The project depends on it.** Add a line under `## Uses`: `- Name — what for`.
  When it is another of the team's repos, put what of it this project runs, reads or must agree with in
  brackets right after the name, in code font: `` - ds-next (`ds-next mcp`) — what for ``.
- **It is part of something already listed**, such as a command that belongs to a listed service. Name it
  on that thing's line under `## Uses`. Do not put it under `## Not used`: it is used.
- **It is only named, or it is another thing with the same word.** Add a line under `## Not used`:
  `- Name — why it is named, and where`. Start the heading below `## Uses` when the page has none.
- **It is used, but is not a platform, a service or a repo**, such as a library in one test. Put it under
  `## Not used` and say exactly that in the reason.
- **It is an everyday tool that nearly every repo names**, such as git, the language or its package
  manager, or **you cannot tell.** Leave it off both lists. Add one line for it to `docs/status.md`, as the
  Shared knowledge section of `AGENTS.md` says, with the lines the judge gave.

Write each name as the flag gives it, so the check finds it. Both lists are what the judge learns from
next, so write what is true, never a line only to quiet the check. Keep the `## Pages` list as it is.
Change no file but `docs/wiki.md` and `docs/status.md`, and do not commit: miki commits what you wrote.
