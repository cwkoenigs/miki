# 17. What lands is what was checked

## Status

accepted

## Context

A sixth outside review, Codex on GPT-6.3-Astra on 2026-12-16, read ADR 016 whole and found 25 gaps. Four
were critical. The watch on the project's wiki put back what changed there while an agent ran, and so could
delete or undo a person's own work made at the same time. The fast-forward could write over a file git
ignores. `miki add` could write over a page a person had staged. `miki sync` could remove a bare repo kept
inside `raw/`, as it has no `.git` entry. The rest were narrower: a commit made while miki worked, a git
filter or hook that changes a file on its way into a commit or into the checkout, a retry that passed a
home page not yet committed, and checks a link target or a spelling could pass.

## Decision

- **miki never writes outside its checkout to undo a run.** A change in the wiki while an agent ran, the
  agent's or a person's, is said and left as it is, and nothing is written. Nothing is put back, so no copy
  is kept. This replaces ADR 016's put-back.
- **What lands is exactly what was checked**: the person's folder is brought over only when it is still on
  the commit and the branch the checkout was made from, only when git committed each file byte for byte as
  the check read it, and never over a file git ignores. The checkout is made with no hook of git's, and must
  be the last commit exactly before anything starts.
- **A run starts only at the top of a repo**, for `miki settle` as for `miki add`.
- **A home page left changed is checked as it would be committed**, on miki's checkout with the person's
  record files copied in, never with the code they have not committed. miki then says what to do and
  returns 1: nothing passes while it is not committed.
- **A copy in `raw/` is renewed file by file**: only files miki copied and committed are removed. A file git
  ignores there, or a repo, is never removed or written through.
- **`miki add` writes a page only where there is none anywhere**: in the folder, staged or committed.
- **An agent's page is a markdown file under `wiki/`**, never a link and never another kind of file. An
  ignored page an agent writes is refused, as ADR 016 should have said.
- **A fact cites its source** (rule 7): an id, number or date in a block with no citation is a finding, not
  checked against every source. A link's target states no fact, in a page or in a source. A source with a
  byte that is not UTF-8 is still read, unless it is binary. The evidence list reads files up to 5 MB.
- **One way to compare a name**, also in decisions: GitLab's names GitLab, and Great GUI names GreatGUI.
- **The judge learns only from a commit**: a flag is taken as settled or gone only when the project has no
  change but miki's list of pages, and a line's text is kept only when the commit holds it exactly.
- **The log names a file in code font**, so a name is never read as a link.
- Each has a test in `SeventhReview` that fails on the code before it, but two guards: a team document
  deleted with nothing else to ingest, which the code before already committed by another path (the
  shortcut that commits only what is open and decided now commits `raw/` too), and a copy `miki sync` wrote
  and did not commit, which renewing file by file must still clear when its source goes.

## Consequences

A run that a person's work overlaps fails more often, and says why; running it again is the remedy. A wiki
page an agent wrote where it may not stays in the wiki until a person removes it. A project with a clean
filter on its record files, or `core.autocrlf`, cannot be settled by miki until the filter is off, as git
would commit other bytes than the check read. Two findings are accepted as they are: each run checks the
repo out once, and the name a finding is known by is its first words.
