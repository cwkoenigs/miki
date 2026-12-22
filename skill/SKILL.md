---
name: miki
description: "Create, connect, reorganize and keep up a project with miki, the one tool for a repo's docs and the team wiki. Use when the user wants to start a new repo or project, set a project up, connect a repo to the wiki, clean up or reorganize a repo's docs, asks what is next, where things were left off or what is open, wants a handoff, wants a repo checked before a push, or wants the wiki updated or opened in the browser. Triggers: miki, check before I push, check the uses list, do my docs agree, contradictions in the docs, are my projects drifting, do my projects agree, best practices across projects, new repo, new project, start a project, set up this repo, connect to the wiki, reorganize the docs, tidy this repo, clean up the docs, what's next, where did we leave off, what is open, anything left, hand this off, open the wiki, show me the docs, update the wiki, ingest."
user-invocable: true
---

# miki

miki makes a repo, keeps its `docs/` as a wiki of its own, and builds one team wiki from every
project. This skill says which miki command to run for what the user asked. It does not repeat the
rules for a project's docs: those are in the project's `AGENTS.md`, in the block between
`<!-- miki:start -->` and `<!-- miki:end -->`, which miki writes. That block is the only copy.
Follow it.

## Before anything

- `miki` is a command on the PATH. If it is not found, stop and tell the user to run
  `./miki install <the wiki repo>` from the miki folder.
- The team wiki's folder is the one line in `~/.miki`. Below it is written `WIKI`. Read the file;
  do not guess the folder.
- Say how long a step takes before you start it, when this skill gives a time.

## What the user asked, and what to run

| The user wants | Go to |
|---|---|
| A new repo or project | New |
| An existing repo set up or connected to the wiki | Connect |
| A repo's docs cleaned up, reorganized, or brought into the layout | Reorganize |
| What is next, where things were left off, what is open, a handoff | Status |
| The repo checked before a push, or its Uses list checked against the code | Check |
| A repo's docs checked against each other, for places that disagree | Compare |
| The wiki brought up to date | Update the wiki |
| To see or read the wiki, or a project's docs, in the browser | Open |

## New

1. Ask for what you do not have: the folder for the new repo, its type, and one line on what it
   does and for whom. To see the types, run `miki new WIKI <folder>` with no type: it prints them.
   `plain` is docs only. A wiki starts with `analysis`, `ml-pipeline`, `python-cli`,
   `python-package` and `streamlit-app`.
2. Run `miki new WIKI <folder> <type> "<the one line>"`. It takes about a second and starts no
   agent. It makes the repo from the wiki's `templates/<type>/`, starts git, writes the README,
   the home page, the log and the status page, and connects the repo to the wiki.
   Run again for the same folder, it changes nothing, or finishes a run that was cut short.
3. Tell the user the folder and what is in it. Do not add files the template did not make.

A new type of project is a new folder in `WIKI/templates/`. Make one only when the user asks.

## Connect

For a repo that exists. First find out how it takes changes: `git status -sb` and
`git log --oneline -5`. Merge commits from pull requests mean it takes changes by pull request.

- It takes pushes to its main branch: run `miki add WIKI .` About 90 seconds, one agent call that
  writes what the project is and uses on its home page.
- It takes changes by pull request: make a new branch first, run
  `miki add WIKI . --by-pull-request`, push the branch and open a pull request. Do not merge it
  unless the user says so. On a branch its remote already has, miki writes nothing there.

Then read what the agent wrote at the top of `docs/wiki.md` and tell the user anything in it that
needs their check. Go on to Reorganize if `miki index .` prints anything.

## Reorganize

Brings a repo that grew by itself into the layout the block describes. Work on a new branch when
the repo takes changes by pull request.

1. Run `miki index .` It prints each thing that is out of place and each link that leads nowhere.
   That list is the work. When it prints neither, the repo is in the layout: say so and stop.
2. **A decision outside `docs/adr/`.** Move it with `git mv` to `docs/adr/<NNN>-<slug>.md`, where
   `NNN` is the next number after the highest there. Keep the numbers the repo already has. Take
   the files in the order of their dates. Under the title add `## Status` and, on the next line,
   one word: `accepted`, `proposed`, `superseded` or `rejected`. When the old name carried a
   date and the file has no date line, add `## Date` with that date, so the move loses nothing.
   Change nothing else in the file.
3. **A decision with no status miki can read.** Add the same two lines.
4. **Which word.** Take it from the file when the file says. Otherwise settle it from evidence in
   the repo, not from memory: `accepted` when what it decided shipped (its pull request merged,
   the code it names is on the main branch, or the changelog cites it), `superseded` when a later
   decision or a later change replaced it, `proposed` when nothing shipped. Check both halves:
   that it shipped, and that it is still there. For the second, read the history after the
   decision's date of the files it names (`git log --since=<date> -- <file>`); code that shipped
   and was later removed is superseded, not accepted. Keep one line of evidence for each.
   Then get a second read from a reviewer that has not seen your words: `/so-codex-review` on
   the branch when it is installed, otherwise a fresh agent. Ask it to give each moved decision
   a status from the repo alone, and compare. Where you agree, that is the status. Where you
   differ, or neither can tell, ask the user, once, with all of those in one list and both
   reads beside each. Put the evidence lines in the pull request or the commit message.
5. **`docs/log.md` or `docs/status.md` is missing.** Run Connect; miki starts them.
6. **Every place that names a moved file.** Find them with `git grep` on the old path, in docs,
   in code comments and in the changelog, and change each to the new path.
7. **Old handoff notes and plans.** Read them for things that are still open. Show the user that
   list and, with their yes, put each as a line in `docs/status.md`. Leave the old files where
   they are: they are history. Write no new handoff note.
8. Run `miki index .` again. Repeat until it prints nothing out of place and no link that leads
   nowhere. Then commit, or open the pull request, with one line per kind of move.

Move nothing outside `docs/` unless the user asks: files at the top of a repo may be served or
read by its code.

## Status

The rules are in the block in `AGENTS.md`. In short: `docs/status.md` is the one place for what
is open. Read it, check each line against this session and against git (`git log --oneline -20`,
the open pull requests), take out what has closed, add what was left open and never written
down, and then answer the user from the file, what waits on them first. For a handoff, do the
same and write nothing else.

If the repo has no `docs/status.md`, it is not connected: run Connect first.

## Check

Run it before a push, and whenever the user asks whether the repo's docs are in step with its code.

1. Run `miki index .` It takes a few seconds and starts no agent. It brings the list of pages up to
   date and prints what is out of place, each link that leads nowhere, and each thing the code may
   use that `## Uses` on `docs/wiki.md` leaves out. That part is read first against the wiki's
   `evidence.md`, lines that show use for certain, then by miki's judge, a small trained model: it
   prints the five it is most sure of, each with the two lines that show it. It also prints each
   thing on `## Uses` that no decision in `docs/adr/` names.
2. For what is out of place or a dead link, go to Reorganize. For a line that says the repo uses
   something of another project which that project does not have: look in the other project for
   what it is called now and correct the brackets on the `## Uses` line, or, when the code here
   still calls the old name, tell the user: the code is what is broken.
3. **Settle what the check printed.** Run `miki settle .` About a minute or two, one agent call:
   the project's agent reads every flag with its lines and writes each thing under `## Uses` or
   under `## Not used` with its reason, and writes the decision for each thing on `## Uses` that
   has none. The rules it follows are `settle.md` in the miki
   folder; they are the only copy. It prints how each thing was settled. The agent works in a
   checkout of the last commit, so it reads committed code only: commit what it should see first.
   miki runs the whole check there, commits the change alone with a line on `docs/log.md`, and
   brings this folder to that commit, unless the check still finds something or the repo takes
   changes by pull request and you are on a branch its remote has.
   When the check still finds something, the answer is written and not committed: finish it by
   hand and commit it, or put it back with `git restore` and settle again. No agent is started
   while `docs/wiki.md`, `docs/status.md`, `docs/log.md` or a decision has changes not committed.
   - Read what it wrote: `git show` or `git diff -- docs/wiki.md docs/status.md docs/log.md docs/adr`. The judge is
     often wrong and the agent can be too, so check each reason against the lines. Fix a wrong
     one by hand, by the same rules.
   - What it could not tell, and each everyday tool, is a line on `docs/status.md`. Tell the user
     those. An everyday tool that nearly every repo names belongs on `WIKI/tools.md`, which
     settles it for every project at once: ask the user before adding a name there, then commit
     that file in the wiki.
   A settled thing is not printed again, under another spelling either: hyphens for spaces, a
   leading "the", or "X CLI" when X is settled. Every flag and how it was settled is kept in
   `WIKI/flags.jsonl`, which the judge learns from next, so the lists say what is true, never a
   line only to quiet the check.
4. Run `miki index .` again. When it still prints a thing, settle it by hand or ask the user, with the lines.
5. Commit `docs/wiki.md`, and any decision written, with the work, the way this repo takes a change to its docs, then push.

When it says no judge is installed, the rest of the check still ran. Tell the user: the judge is
set up with `miki install WIKI <the judge's folder>`.

## Compare

Run `miki compare .` It finds where the repo's committed documents disagree with each other. The first
run on a repo asks a model several times and can take some minutes; when nothing changed it asks nothing.
It prints each pair of places with the words of both, and changes nothing in the repo.

1. Open both places and read around them. The model can be wrong: tell the user when a pair does not
   disagree, and change nothing for it.
2. Settle a real one in the repo. When one document is wrong, correct it from the code or from the
   decision that holds. When a later decision replaced an earlier one, mark the earlier one
   `superseded` and add `Supersedes:` to the later one. When you cannot tell which is right, ask the user.
3. Commit, and run it again: it reads only what changed.

When it says the run did not finish, no answer is a pass. Read the reason it gives, such as a sign-in, tell
the user, and run it again after.

## Drift

Run `miki drift WIKI`, the folder `~/.miki` names. It finds where the projects decided the same question differently.
The questions are in the wiki's `practices.md`: when the user names a practice that is not there, offer to add it.
The first run can take many minutes; when no decision changed it asks nothing. It changes nothing in a project.

1. Open the records of each question under Drift. The model can be wrong: say so when two choices do not differ.
2. A project that drifts is settled in that project, by the user's choice: its decision changes, or a decision of
   its own gives the reason with the line `Exception to: team/ADR-NNN`. Do not write either without being asked.
3. A question with no team decision is settled for all by one in the `team` project. Offer it; do not write it unasked.

When it says the run did not finish, no answer is a pass: run it again.

## Open

Run `miki open --no-browser` in the background: it serves until it is stopped. Give the user the address it
prints, and open it for them where you can. A project is at `/raw/<project>/`, on its README. It shows what
the last `miki sync` copied, with the date: when that is old, say so, and offer to update the wiki.

## Update the wiki

Run `miki ingest WIKI`. A project's first read takes about 3 minutes; when nothing changed it
takes seconds and starts no agent. A change to a status page alone costs no agent call. Read the
last lines it prints: findings left open are for a project to settle, and it names the file.
`WIKI/wiki/index.md` is the way in, and `WIKI/wiki/status.md` shows what is open in every
project.
