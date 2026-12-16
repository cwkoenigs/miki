# 18. Check the source and destination before writing

## Status

accepted

## Context

On 2026-12-16 the three-project proof passed on ce2b9ea, but the seventh outside review
found ten problems, one critical and five high. Direct sync could delete a draft. A hook
could change a checked page and stage the rewrite. A failed settle or a handoff for a pull
request could write over a newer commit.

Reviews eight through eleven found the same problems on other paths. A Git filter could
hide an edit. A hook could pick up a draft during connection or home-page refresh. A document
could disappear between checking and staging. A citation with spaces or an apostrophe could
take its evidence from a folder whose name was the first word of the missing file.

The proof also exposed a gap in its own score. A decision reached the wiki, but the list on
the project's committed home page still lacked it. The agent had already answered every
question, so there was no settlement commit to take the list that `miki index` had written.

## Decision

- A direct sync records hashes of the copies it wrote, and which it deleted, in the worktree's
  Git directory. It replaces a copy only if the bytes still match its record or the wiki commit.
  A clean Git status is not proof. Once Git records a deletion the local marker is obsolete.
- Plan removals and writes together for project copies and team documents. A document can
  become a directory and back. A change of case is a rename, even on a Mac.
- Commit the connection files and refresh a clean home page in a separate checkout. A hook
  there cannot pick up the person's draft. On a page being edited, refresh only the list.
  A change to the list alone can be committed from the committed docs. If index also changed
  link labels, the whole page must match what miki regenerates from the last commit. If a
  discarded draft leaves a stale link, refresh the list without an empty commit.
- Check that the index holds all the files that were checked, byte for byte. Save the tree
  before commit hooks run. Accept only that tree with the starting commit as its parent.
  A hook may reject a commit but may not rewrite the answer. An agent edits, never stages.
- Check the original branch, commit and affected files before handing over even an uncommitted
  answer. A conflict in one file stops the handoff. Stage matching copies for the fast-forward
  without moving working files aside or rewriting a growing flag log.
- A heading ends on its own line. Read each citation separately and resolve its whole address
  before expanding a directory. A link destination states no fact in either direction.
  Read text with a bad byte the same way when checking a claim and when remembering it.

## Verification

The first 33 cases in `EighthReview` failed on ce2b9ea. Six more failed on the revision the
eleventh review read. The twelfth review approved with no critical or high findings. It noted
one remaining false conflict on the first sync after ingesting a case-only rename. Extending
the rename test reproduced it, and dropping obsolete deletion markers fixed it. The outside
reviews were read-only, using GPT-6.3-Astra at extra-high reasoning.

The real-agent proof tagged `failsafe-12` found all three planted dependencies, with no
false flags, in six calls and 342.6 seconds. Two projects still had uncommitted link-label
changes. The fortieth new test reproduced this case. Replaying the update after the fix took
one agent call. All 18 committed documents matched their copies byte for byte, all three
home pages listed every other document, and there were no open findings. An immediate
second ingest made no commit and started no agent. The final local suite passed all 246 tests.

## Consequences

An automatic connection or home-page commit costs a checkout. An unchanged page does not.
A repository with work in progress, active commit hooks and no first commit has no checkout
to isolate those hooks in yet. An edited copy may need to be moved aside before retrying.
Removing the local sync record makes miki conservative about replacing uncommitted files.
These checks do not lock out someone editing a file at the instant it is written.
