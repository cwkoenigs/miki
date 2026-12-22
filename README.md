# miki

One wiki for all your projects, curated from the `docs/` folder each project already has.

[Current status and next steps](docs/status.md) · [Design decisions](docs/wiki.md#adr)

```text
miki/
├── miki              the command: init, install, new, add, index, settle, compare, drift, sync, check, open, ingest
├── skill/SKILL.md    miki's skill: tells an agent which command to run for what it was asked
├── judge.py          runs the trained judge that checks a project's Uses list; needs torch, and miki does not
├── compare.py        finds where one project's documents disagree with each other; a program of its own, as the judge is
├── drift.py          finds where the projects decided the same question differently, and which of them drift; a program of its own
├── view.py           shows the wiki in the browser, with its look in view.css; a program of its own, with nothing to install
├── rules.md          the ingest rules, copied into the wiki as its AGENTS.md
├── project.md        the rules a project's agent follows; `miki add` writes them into the project's AGENTS.md
├── settle.md         the rules for settling what the check flagged, given to a project's agent by `miki settle`
├── adr-template.md   the one way to write a decision, which miki reads; `miki add` copies it into a project as `docs/adr/000-template.md`
├── tools.md          the starter list of everyday tools no project is asked about; `miki init` copies it into the wiki
├── evidence.md       the starter list of code that shows a thing is used for certain; `miki init` copies it into the wiki
├── practices.md      the starter list of questions every project has to settle, which `miki drift` asks; `miki init` copies it into the wiki
├── templates/        the five types of project `miki new` makes; `miki init` copies them into the wiki
├── DESIGN.md         what miki believes, how each command runs, where everything lives, and the contract between its parts
├── known-misses.md   mistakes the challenge caught, and the rule that fixed each
├── docs/             miki's own record, kept the way it asks every project to: wiki.md, status, log
│   ├── adr/          why miki is built as it is: one decision to a file
│   └── notes/        ideas that are not built: a judge that runs in Snowflake
├── Makefile          make test, make e2e
└── tests/
    ├── test_miki.py      fast tests with a stand-in agent
    ├── test_e2e.py       one end-to-end run with Haiku, only on request
    ├── fake_agent.py     the stand-in agent
    ├── test_compare.py   fast tests of miki compare, with a stand-in reader
    ├── test_compare_cases.py, compare_cases.json   made-up documents miki compare has to get right, read by Claude only on request
    ├── fake_reader.py    the stand-in reader
    ├── test_drift.py     fast tests of miki drift, with a stand-in reader, fake_drift_reader.py
    ├── test_drift_cases.py, drift_cases.json   made-up decisions miki drift has to get right, read by Claude only on request
    ├── test_view.py      fast tests of miki open: how a document is shown, and what the server refuses
    ├── fake_judge.py     the stand-in judge
    ├── haiku_agent.sh    Claude Code on Haiku, for the end-to-end run
    ├── area.py           copies the fixtures into a temporary folder as git repos
    └── fixtures/         two tiny projects, alpha and beta
```

## How it works

```text
my-project/docs/   →   wiki/raw/my-project/   →   wiki/wiki/   →   every project reads it
(written as work)      (a read-only copy)          (curated)
```

- A project keeps its knowledge where it already does: decisions in `docs/adr/`, findings in `docs/notes/`. miki adds one block to its `AGENTS.md`, nothing else. The project stays standalone. The block asks the project's agent to keep a pointer, `docs/wiki.md`: what the project is, the platforms, services and repos it uses, and its key docs. The ingest reads it first. The block also asks for a change log, `docs/log.md`: one dated line for each change to what the project uses, runs on or decides.
- miki has one skill, `skill/SKILL.md`, and `miki install MAIN` sets a machine up for it: it puts `miki` on the PATH, links the skill at `~/.claude/skills/miki`, where Claude Code and Cortex Code both find skills, and notes the wiki's folder in `~/.miki`. The skill says which command to run when someone asks for a new repo, for a repo to be connected or reorganized, for what is next, or for the wiki to be updated. It does not repeat the rules for a project's docs: those are in the block miki writes into the project's `AGENTS.md`, the only copy.
- The agent miki starts is Claude Code, or Cortex Code on a machine that has no `claude`. Where both are installed, `MIKI_AGENT=cortex` or `MIKI_AGENT=claude` picks one. Any other command in `MIKI_AGENT` is started as it is, with the request as its last word. miki holds Claude Code and Cortex Code to finding, reading and writing files. Cortex Code's part is tested with a stand-in only: `cortex exec` is not offered to subscription and trial accounts, so its first full run needs a team account.
- `miki index` also prints what is out of place in a project: a decision outside `docs/adr/`, a decision whose status miki cannot read, and a log or a status page that is missing. The skill works through that list to reorganize a repo, and is done when the list is empty.
- miki finds a project's wiki from the project itself: the wiki its block in `AGENTS.md` leads to, when that wiki lists it. A project no wiki lists is checked, and nothing is written to any wiki for it. `~/.miki` is only for the skill.
- `miki index` has a judge check what a project says it uses against its code. The judge is a small trained model, a BERT, that reads a line of the repo naming a thing and says whether the line shows the project using it or only naming it. miki looks through every file git does not ignore for the names the judge was trained on and the names other projects in the wiki list, first flags every line the wiki's `evidence.md` lists, such as `import snowflake.connector` for Snowflake, which shows use for certain and needs no judge, then has the judge read up to eight lines for each other name that the home page has not settled, and prints the five it is most sure of, each with the two lines that show it most: `docs/wiki.md does not list Slack, which the code may use: app.py:1, app.py:5`. A thing is settled by a line under `## Uses`, or by a line under `## Not used` that says why it is named and where; a thing named anywhere on a line of either list is settled too, and so is one written there another way (hyphens for spaces, a leading "the", or "X CLI" when X is there). The everyday tools that nearly every repo names, such as git, the language and its package manager, are settled once for every project in the wiki's `tools.md`, which `miki init` starts and the team keeps. The two lists are what the judge is trained on next. No agent is called: whoever ran the check settles the lines, which in the skill is the session that is about to push. The judge is its own program, `judge.py`, run with the Python its folder names, so miki itself still needs nothing installed. `miki install MAIN JUDGE` tries the judge once and notes its folder in `~/.config/miki/judge.json`; on a machine with no judge the rest of `miki index` runs, and checks the Uses list only against the lines `evidence.md` lists. The training, and the `bundle` step that makes a trained judge's folder, are in `../wiki-challenge/train`.
- A project says what it uses of another project in the wiki on that project's `## Uses` line, in brackets right after the name and in code font: `` - ds-next (`ds-next mcp`, `ds-next decide`) — what for ``. `miki index` looks for each one, as text, in the other project's committed files, and prints the ones that are not there: a command that was renamed or removed shows in every project that uses it, the next time it is checked. No model reads it. Code font anywhere else on the line is the project's own and is not looked for.
- Each thing under `## Uses` needs a decision that chose it: a file in `docs/adr/`, proposed or accepted, that names it. `miki index` prints each one with none, and each one no proposed or accepted decision names. A decision git ignores does not count: it never reaches the wiki. The block asks the project's agent to write the decision in the same change that adds the thing, and each scaffold starts the project with decision 001, the scaffold and what it brings.
- `miki settle` has the project's own agent settle what the check flagged, in one call. It is given every flag with its lines, every thing on `## Uses` with no decision, and the rules in `settle.md`, and writes each thing under `## Uses` or under `## Not used` with its reason, and each missing decision; what it cannot tell, and each everyday tool, goes on the project's status page. Then the judge reads the project again, so each answer is checked: miki prints how each thing was settled and what is left open. It commits the home page, the status page, the log and the decisions alone, the way `miki add` commits the home page. It commits nothing while the check still finds something, and nothing when the agent changed any other file: the agent works in miki's own checkout, which is thrown away. When nothing is flagged and no decision is missing, it starts no agent.
- `miki compare` finds where a project's committed documents disagree with each other. A model with no tools lists what each document states, with words copied from it, and plain code looks the words up: a statement whose words are not there is left out. It then compares the statements, and judges each pair three times with the lines around both. A decision that is no longer in force, a proposal, a log and a design handoff (a folder named `design_handoff…`) are not compared, but two accepted decisions where the later one reverses the earlier are a disagreement until the earlier one is marked superseded. It prints both places and changes nothing in the project. What was read and judged is committed to the wiki, in `compared/<project>.json`, so a document is read again only when it changes. `MIKI_READER` picks the reader: `claude`, `cortex`, or a command that gets the request on stdin and prints the answer.
- `miki drift` finds where the wiki's projects decided the same question differently. The questions are the wiki's `practices.md`, a list the team keeps, and each decision of the team's. A model with no tools says which of them each decision record answers, with words copied from it that plain code looks up, and sorts the answers to one question, three times over, into those that chose the same and those that did not. Plain code alone says who drifts: a project that departs from a decision of the `team` project, or, where the team has not decided, from what more than half of at least three projects chose. A project with a reason to differ gives it in a decision of its own with the line `Exception to: team/ADR-NNN`. It changes nothing in a project. What was read and judged is committed to the wiki, in `drift.json`.
- `miki open` shows the wiki in the browser, on this machine only. A project opens on its README, with all its documents beside it, by title; what the wiki says about it, what is open in it and where its documents disagree are links in the same list. The search box looks through every document. It only reads, and reads each page from disk when it is opened, so there is nothing to build or refresh. A document shows as new as the last `miki sync` or `miki ingest`, with the date.
- Every flag is kept. The wiki's `flags.jsonl` gets one line when the judge first flags a thing in a project, with its score and the lines that showed it, and one line when the thing is settled, with the list that settled it: `uses`, `not used`, `tools`, or `gone` when the code no longer shows it. A flag still open is not written again. The text of a line is kept only from a file the project has committed. `miki ingest` commits the log with the wiki. It is what the judge is trained on next: the flags it raised, and which of them were right.
- `miki new` makes a new repo and connects it in one command, with no agent. Its files come from a template, a folder in the wiki repo: `templates/<type>/`. A folder or file named `dot-x` becomes `.x`, `__package__` becomes the project's name as Python spells it, and `{{name}}`, `{{package}}`, `{{purpose}}` and `{{purpose_json}}` are filled in. `miki init` puts the kit's five types there, and they are the team's own from then on: `analysis`, `ml-pipeline`, `python-cli`, `python-package` and `streamlit-app`, each with its code layout, a first test, a `pyproject.toml` for uv, a GitLab CI file, and a home page that already says what the scaffold brings, so a new project passes `miki index` at once; none has a dependency a team has to host. A new type of project is a new folder there, and the type `plain` needs no template. miki then starts the git repo, writes the README, the home page with the purpose on it, the log and the status page, and connects the project as `miki add` does.
- `miki add` leaves a project fully connected in one go, and can be run again. It writes miki's block into `AGENTS.md`; adds the lines `@AGENTS.md` and `@docs/status.md` to the project's `CLAUDE.md`, or makes one, so Claude Code reads the block and the status page; starts `docs/status.md` if the project has none; writes the home page; and asks the project's own agent, once, to say at the top of the home page what the project is and what it uses. A home page that already has `## Uses` is not asked about.
- A project's `docs/` is a wiki of its own, and `docs/wiki.md` is its home page. `miki index` writes the list of pages on it with no agent: every file in `docs/` as a link under its folder, whatever the folders are called, and each decision with its status. What the project's agent wrote above the list is kept, but for one thing: a link there whose words name an id, a number, a date or a name in code font that its page does not state gets the page's title, and miki says so. A home page cannot keep an id its page dropped. The block in `AGENTS.md` says the same to the project's agent: a fact is kept in one doc, the home page and the wiki only repeat it, and when they differ the doc is right, so the agent copies it onto the home page and writes no status line asking which is right. It also prints each link in `docs/` that leads nowhere. `miki add`, `miki sync` and `miki ingest` do the same for every project, listing the files it has committed, and commit the home page there by itself; anything a person has staged in the project stays staged, and a home page with changes of its own gets only the generated list, not edits to the words above it. A page removed locally stays removed.
- Each project has one place for what is open right now: `docs/status.md`. It answers "where did we leave off?" without anyone rebuilding the list from a chat. One line for each open thing, under `## Waiting on <name>`, `## Known wrong` or `## Next`, with the date it came up and where the detail is. The block in `AGENTS.md` tells the project's agent to add the line in the turn a thing is left open, to take it out in the change that closes it, to check each line when it reads the page and take out one that is no longer true, and to answer "what is next?" from the file. `miki add` starts the page and adds the line `@docs/status.md` to the project's `CLAUDE.md`, so Claude Code has the page in front of it at the start of every session and again after its context fills. The page is first on the project's home page.
- `wiki/status.md` shows what is open in every project. miki copies it from each project's status page with no agent, on every `miki sync` and `miki ingest`, so a change to a status page costs no agent call. A line that names an id or a file the projects' docs stated once and state no more is not shown there: the page says how many lines were left out, and the project's own page keeps them for its next session to check. So a line about a finding that was dropped or renamed does not stay in front of the team while its project is quiet. Under each project it says when the page was last changed and how many commits outside `docs/` came after it, which is how a page nobody kept up shows.
- A direct `miki sync` remembers the hashes of copies it leaves uncommitted in the wiki's Git directory, not in the shared pages. If a draft or an edited copy is in the way, move it aside and run the sync again. Files it did not copy are left alone.
- A project whose current branch has no `docs/wiki.md` is left alone by `miki sync` and `miki ingest`: nothing is read from it or committed in it, and miki says so. This is a project that was connected on a branch that has not been merged yet.
- A project that takes changes by pull request is connected with `miki add MAIN PROJECT --by-pull-request`, run on a new branch. miki remembers it in `miki.json`. From then on miki commits in that project only on a branch its remote does not have: on any other branch, `miki add` writes nothing and says to make a branch, and `miki sync` and `miki ingest` write the list of pages on the home page and leave it for the next pull request to carry.
- The wiki does not retell a project. A project's page in the wiki says what it is, links its own docs, lists what it uses and its decisions, and stops there. `wiki/index.md` links each project's docs too.
- The wiki's `AGENTS.md` is a copy of the kit's `rules.md`. When the kit's rules have changed, the next `miki ingest` copies them in and has every source read again, so the pages follow the new rules without being asked.
- When the wiki repo has a remote, `miki ingest` pushes it after it commits, so the copy people read there is never behind. A push that fails is said and the commits are kept.
- `miki ingest` copies each project's committed `docs/`, and its other `.md` and `.rst` files such as the README (not those in hidden folders such as `.agents/`), into the wiki's `raw/`. Then it makes one agent call to curate what changed into `wiki/`.
- Decisions are ADRs, one file each in `docs/adr/`, written as in `adr-template.md`, which `miki add` copies into a project that has no template of its own as `docs/adr/000-template.md`: a title, `## Status` with proposed, accepted, superseded or rejected, and `Supersedes: ADR-003` (or `oinkr/ADR-003`) when one replaces another. A status written inline, as in `**Status:** Accepted`, is read too; Draft counts as proposed; and a file numbered 000 is a template, not a decision. The replacement declares it, so a decision can replace one from another project. Ids are scoped by project: `oinkr/ADR-003`. Decisions for every project live in a project of their own, added as `team`; its ADRs may say `Not: pixi`. After each ingest, miki writes `wiki/decisions.md` from the ADRs alone, with no agent: each decision, its status and what replaced it.
- A document that belongs to no project, such as a news article, goes into `raw/docs/`, and the same ingest reads it.
- After the agent call, `miki ingest` checks its own work with no agent: every name in code font and every word with a digit in it, such as an id or a date, that a page states has to be in the source the page names. It also checks that `wiki/index.md` links each project's home page, `raw/<project>/docs/wiki.md`, so the index leads into every project's own docs, that it links `wiki/status.md`, and that a thing two or more pointers list under `## Uses` has a topic page that cites each of those projects, that every file in a project's `docs/notes/` is cited by some page, and that a page citing a replaced decision also cites the one that replaced it. It checks the ADRs too: one with no status it can read, two with one number, a `Supersedes:` naming no ADR or going round in a circle, a replaced decision still marked accepted, and a project that uses what a `team` decision rules out. Those are for the project to fix, so they are logged, and no agent is called for them. When a page is wrong, cites a file that is gone, a used thing has no page, or a note is cited nowhere, one more agent call repairs it. `miki check` prints the findings.
- `findings.jsonl` logs one line for each wrong page, with whether the repair fixed it, and one line for each ingest naming the files with something the agent left out, which costs no call, and one line for each ADR finding a project has to fix. The log is the evidence for deciding later whether miki should learn from its fixes.

## Start from nothing

On a machine with only a `dev` folder. It needs git, Python 3 and one agent that is signed in: Claude Code (`claude`) or Cortex Code (`cortex`).

```bash
cd ~/dev
git clone https://github.com/cwkoenigs/miki.git   # the tool: the only thing you clone
cd miki
./miki init ../miki-wiki                          # miki makes the wiki: its rules, an empty front page, no projects
./miki install ../miki-wiki                       # miki on the PATH, its skill for the agent, the wiki noted in ~/.miki
miki new ../miki-wiki ../my-tool python-cli "What it does and for whom"   # a new project. For a repo you have: miki add ../miki-wiki ../that-repo
miki ingest ../miki-wiki                          # write the wiki's pages from every connected project
```

```text
dev/
├── miki/         cloned: the tool
├── miki-wiki/    made by miki init: the wiki
└── my-tool/      made by miki new: a project, with its docs pages
```

- `miki install` makes `~/.local/bin/miki` a link to the clone. That folder has to be on the PATH, and the clone has to stay where it is.
- A new wiki starts with five types of project in its `templates/`: `analysis`, `ml-pipeline`, `python-cli`, `python-package` and `streamlit-app`. `plain` makes a README and the docs pages only. Change a type, or add one, in the wiki repo.
- The judge does not come with the clone. Without one every command runs, and `miki index` checks `## Uses` only against the lines `evidence.md` lists. With one, `miki install` takes its folder as a second word.

## Use it

```bash
./miki init ../my-wiki                    # make the wiki repo
./miki install ../my-wiki                 # once per machine: miki on the PATH, its skill for the agents, the wiki noted in ~/.miki
./miki install ../my-wiki ../wiki-challenge/train/judge-out/base/all   # the same, and note the trained judge that checks each Uses list
./miki new ../my-wiki ../my-tool python-cli "What it does and for whom"   # make a new repo from templates/python-cli and connect it: a second, no agent
./miki add ../my-wiki ../my-project       # connect a project that exists: one agent call in the project, about 90 seconds
./miki add ../my-wiki ../my-project --by-pull-request   # the same, for a project that takes changes by pull request: run it on a new branch
./miki index ../my-project                # list every file in its docs/ on its home page, and print what is out of place and what the code may use that Uses leaves out: seconds, no agent
./miki settle ../my-project               # have its agent settle what the check flagged: one agent call, a minute or two
./miki compare ../my-project              # find where its committed documents disagree with each other: several model calls the first time, none when nothing changed
./miki drift ../my-wiki                   # find where the projects decided the same question differently: several model calls the first time, none when nothing changed
./miki ingest ../my-wiki                  # curate what changed, then commit: about 3 minutes for a project's first read
./miki open ../my-wiki                    # read it all in the browser, each project from its README: no agent. On a machine miki install set up: miki open
```

Every command can be run again. When nothing changed, it changes nothing and starts no agent.

## How to test

```bash
make test   # local tests, no model called
make e2e    # about a minute, a few calls to Haiku
make cases  # the saved cases of miki compare and miki drift, read by Claude
```

- **`make test`** runs miki on the two projects in `tests/fixtures/`, copied into a temporary folder, with a stand-in agent set through `MIKI_AGENT`. It checks that sync copies only committed docs and prose, that one ingest makes one call, that running again changes nothing and starts no agent, that a wrong page is repaired and logged, that a used thing with no page is found and repaired, that a note no page cites is found and repaired, that what the agent left out is logged without a call, and that decisions are read as declared: the decisions page, a page citing a replaced decision, each broken ADR found once, and a `team` decision ruling out what a project uses. It checks `miki install` in a stand-in home folder, and that `miki index` prints what is out of place until it is moved. It checks `miki new`: a repo is made from a template with its names filled in and comes out connected with no agent call, `plain` needs no template, a new project gets the template for a decision while one a project already has is left alone, and an unknown type or a folder that is there changes nothing. It checks the status page: `miki add` starts it and leads Claude Code to it, a page the project already keeps is left alone, a line left open reaches `wiki/status.md` with no agent call and with its links still working, and work that came after the page shows. It also runs `miki index` on a project shaped like a real one, with folders miki has no name for, a decision template numbered 000 and status written inline as `**Status:** Accepted`: every file is listed, a new file joins the list, a broken link is printed, and the wiki reads those statuses. It checks the judge's part of `miki index` with a stand-in judge, `tests/fake_judge.py`, so no model is loaded: a thing the code uses and the list leaves out is printed with its lines, a line under `## Uses` or `## Not used` settles it, `## Not used` needs a reason, only the strongest five are printed, what other projects use is looked for, a file git ignores is not read, the rest of the report runs with no judge, and `miki install` notes only a judge that answers. It also holds a case for each failure the outside reviews found, `FailSafe`, `SecondReview`, `ThirdReview`, `FourthReview`, `FifthReview`, `SixthReview`, `SeventhReview` and `EighthReview` (ADRs 012 to 018): an agent that writes where it may not, git that refuses, a change of a person's own, a name that leads elsewhere, a check that held on only one path, and a failure followed by a retry.
- **`make cases`** has Claude read the made-up documents in `tests/compare_cases.json`: disagreements `miki compare` has to catch, and near misses it has to leave alone; `tests/drift_cases.json` holds the same for `miki drift`. When it gets one wrong in use, add a case like it.
- **`make e2e`** runs the same projects with Claude Code on Haiku: ingest, run again, change a fact. It needs `claude` signed in, and runs only when asked.
- **Comparing miki with other wiki kits** is the job of `../wiki-challenge`, a neutral test that runs every kit on the same sample projects.
