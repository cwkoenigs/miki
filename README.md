# miki-kit

One wiki for all your projects, curated from the `docs/` folder each project already has.

```text
miki-kit/
├── miki              the command: init, install, new, add, index, sync, check, ingest
├── skill/SKILL.md    miki's skill: tells an agent which command to run for what it was asked
├── judge.py          runs the trained judge that checks a project's Uses list; needs torch, and miki does not
├── rules.md          the ingest rules, copied into the wiki as its AGENTS.md
├── adr-template.md   the one way to write a decision, which miki reads
├── tools.md          the starter list of everyday tools no project is asked about; `miki init` copies it into the wiki
├── DESIGN.md         what miki believes, how each command runs and where everything lives, as three trees
├── known-misses.md   mistakes the challenge caught, and the rule that fixed each
├── Makefile          make test, make e2e
└── tests/
    ├── test_miki.py      fast tests with a stand-in agent
    ├── test_e2e.py       one end-to-end run with Haiku, only on request
    ├── fake_agent.py     the stand-in agent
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
- miki has one skill, `skill/SKILL.md`, and `miki install MAIN` sets a machine up for it: it puts `miki` on the PATH, links the skill where Claude Code finds skills, and notes the wiki's folder in `~/.miki`. The skill says which command to run when someone asks for a new repo, for a repo to be connected or reorganized, for what is next, or for the wiki to be updated. It does not repeat the rules for a project's docs: those are in the block miki writes into the project's `AGENTS.md`, the only copy.
- `miki index` also prints what is out of place in a project: a decision outside `docs/adr/`, a decision whose status miki cannot read, and a log or a status page that is missing. The skill works through that list to reorganize a repo, and is done when the list is empty.
- `miki index` has a judge check what a project says it uses against its code. The judge is a small trained model, a BERT, that reads a line of the repo naming a thing and says whether the line shows the project using it or only naming it. miki looks through every file git does not ignore for the names the judge was trained on and the names other projects in the wiki list, has the judge read up to eight lines for each name that the home page has not settled, and prints the five it is most sure of, each with the two lines that show it most: `docs/wiki.md does not list Slack, which the code may use: app.py:1, app.py:5`. A thing is settled by a line under `## Uses`, or by a line under `## Not used` that says why it is named and where; a thing named anywhere on a line of either list is settled too, and so is one written there another way (hyphens for spaces, a leading "the", or "X CLI" when X is there). The everyday tools that nearly every repo names, such as git, the language and its package manager, are settled once for every project in the wiki's `tools.md`, which `miki init` starts and the team keeps. The two lists are what the judge is trained on next. No agent is called: whoever ran the check settles the lines, which in the skill is the session that is about to push. The judge is its own program, `judge.py`, run with the Python its folder names, so miki itself still needs nothing installed. `miki install MAIN JUDGE` tries the judge once and notes its folder in `~/.config/miki/judge.json`; on a machine with no judge the rest of `miki index` runs and says the Uses list was not checked. The training, and the `bundle` step that makes a trained judge's folder, are in `../wiki-challenge/train`.
- `miki new` makes a new repo and connects it in one command, with no agent. Its files come from a template, a folder in the wiki repo: `templates/<type>/`. A folder or file named `dot-x` becomes `.x`, `__package__` becomes the project's name as Python spells it, and `{{name}}`, `{{package}}`, `{{purpose}}` and `{{purpose_json}}` are filled in. A new type of project is a new folder there, and the type `plain` needs no template. miki then starts the git repo, writes the README, the home page with the purpose on it, the log and the status page, and connects the project as `miki add` does.
- `miki add` leaves a project fully connected in one go, and can be run again. It writes miki's block into `AGENTS.md`; adds the lines `@AGENTS.md` and `@docs/status.md` to the project's `CLAUDE.md`, or makes one, so Claude Code reads the block and the status page; starts `docs/status.md` if the project has none; writes the home page; and asks the project's own agent, once, to say at the top of the home page what the project is and what it uses. A home page that already has `## Uses` is not asked about.
- A project's `docs/` is a wiki of its own, and `docs/wiki.md` is its home page. `miki index` writes the list of pages on it with no agent: every file in `docs/` as a link under its folder, whatever the folders are called, and each decision with its status. What the project's agent wrote above the list is kept. It also prints each link in `docs/` that leads nowhere. `miki add`, `miki sync` and `miki ingest` do the same for every project, listing the files it has committed, and commit the home page there by itself; anything a person has staged in the project stays staged, and a home page with changes of its own is written and left for the project to commit.
- Each project has one place for what is open right now: `docs/status.md`. It answers "where did we leave off?" without anyone rebuilding the list from a chat. One line for each open thing, under `## Waiting on <name>`, `## Known wrong` or `## Next`, with the date it came up and where the detail is. The block in `AGENTS.md` tells the project's agent to add the line in the turn a thing is left open, to take it out in the change that closes it, and to answer "what is next?" from the file. `miki add` starts the page and adds the line `@docs/status.md` to the project's `CLAUDE.md`, so Claude Code has the page in front of it at the start of every session and again after its context fills. The page is first on the project's home page.
- `wiki/status.md` shows what is open in every project. miki copies it from each project's status page with no agent, on every `miki sync` and `miki ingest`, so a change to a status page costs no agent call. Under each project it says when the page was last changed and how many commits outside `docs/` came after it, which is how a page nobody kept up shows.
- A project whose current branch has no `docs/wiki.md` is left alone by `miki sync` and `miki ingest`: nothing is read from it or committed in it, and miki says so. This is a project that was connected on a branch that has not been merged yet.
- A project that takes changes by pull request is connected with `miki add MAIN PROJECT --by-pull-request`, run on a new branch. miki remembers it in `miki.json`. From then on miki commits in that project only on a branch its remote does not have: on any other branch, `miki add` writes nothing and says to make a branch, and `miki sync` and `miki ingest` write the list of pages on the home page and leave it for the next pull request to carry.
- The wiki does not retell a project. A project's page in the wiki says what it is, links its own docs, lists what it uses and its decisions, and stops there. `wiki/index.md` links each project's docs too.
- The wiki's `AGENTS.md` is a copy of the kit's `rules.md`. When the kit's rules have changed, the next `miki ingest` copies them in and has every source read again, so the pages follow the new rules without being asked.
- When the wiki repo has a remote, `miki ingest` pushes it after it commits, so the copy people read there is never behind. A push that fails is said and the commits are kept.
- `miki ingest` copies each project's committed `docs/`, and its other `.md` and `.rst` files such as the README (not those in hidden folders such as `.agents/`), into the wiki's `raw/`. Then it makes one agent call to curate what changed into `wiki/`.
- Decisions are ADRs, one file each in `docs/adr/`, written as in `adr-template.md`: a title, `## Status` with proposed, accepted, superseded or rejected, and `Supersedes: ADR-003` (or `oinkr/ADR-003`) when one replaces another. A status written inline, as in `**Status:** Accepted`, is read too; Draft counts as proposed; and a file numbered 000 is a template, not a decision. The replacement declares it, so a decision can replace one from another project. Ids are scoped by project: `oinkr/ADR-003`. Decisions for every project live in a project of their own, added as `team`; its ADRs may say `Not: pixi`. After each ingest, miki writes `wiki/decisions.md` from the ADRs alone, with no agent: each decision, its status and what replaced it.
- A document that belongs to no project, such as a news article, goes into `raw/docs/`, and the same ingest reads it.
- After the agent call, `miki ingest` checks its own work with no agent: every name in code font and every word with a digit in it, such as an id or a date, that a page states has to be in the source the page names. It also checks that `wiki/index.md` links each project's home page, `raw/<project>/docs/wiki.md`, so the index leads into every project's own docs, that it links `wiki/status.md`, and that a thing two or more pointers list under `## Uses` has a topic page that cites each of those projects, that every file in a project's `docs/notes/` is cited by some page, and that a page citing a replaced decision also cites the one that replaced it. It checks the ADRs too: one with no status it can read, two with one number, a `Supersedes:` naming no ADR or going round in a circle, a replaced decision still marked accepted, and a project that uses what a `team` decision rules out. Those are for the project to fix, so they are logged, and no agent is called for them. When a page is wrong, cites a file that is gone, a used thing has no page, or a note is cited nowhere, one more agent call repairs it. `miki check` prints the findings.
- `findings.jsonl` logs one line for each wrong page, with whether the repair fixed it, and one line for each ingest naming the files with something the agent left out, which costs no call, and one line for each ADR finding a project has to fix. The log is the evidence for deciding later whether miki should learn from its fixes.

## Use it

```bash
./miki init ../my-wiki                    # make the wiki repo
./miki install ../my-wiki                 # once per machine: miki on the PATH, its skill for the agents, the wiki noted in ~/.miki
./miki install ../my-wiki ../wiki-challenge/train/judge-out/base/all   # the same, and note the trained judge that checks each Uses list
./miki new ../my-wiki ../my-tool python-cli "What it does and for whom"   # make a new repo from templates/python-cli and connect it: a second, no agent
./miki add ../my-wiki ../my-project       # connect a project that exists: one agent call in the project, about 90 seconds
./miki add ../my-wiki ../my-project --by-pull-request   # the same, for a project that takes changes by pull request: run it on a new branch
./miki index ../my-project                # list every file in its docs/ on its home page, and print what is out of place and what the code may use that Uses leaves out: seconds, no agent
./miki ingest ../my-wiki                  # curate what changed, then commit: about 3 minutes for a project's first read
```

Every command can be run again. When nothing changed, it changes nothing and starts no agent.

## How to test

```bash
make test   # about 10 seconds, no model called
make e2e    # about a minute, a few calls to Haiku
```

- **`make test`** runs miki on the two projects in `tests/fixtures/`, copied into a temporary folder, with a stand-in agent set through `MIKI_AGENT`. It checks that sync copies only committed docs and prose, that one ingest makes one call, that running again changes nothing and starts no agent, that a wrong page is repaired and logged, that a used thing with no page is found and repaired, that a note no page cites is found and repaired, that what the agent left out is logged without a call, and that decisions are read as declared: the decisions page, a page citing a replaced decision, each broken ADR found once, and a `team` decision ruling out what a project uses. It checks `miki install` in a stand-in home folder, and that `miki index` prints what is out of place until it is moved. It checks `miki new`: a repo is made from a template with its names filled in and comes out connected with no agent call, `plain` needs no template, and an unknown type or a folder that is there changes nothing. It checks the status page: `miki add` starts it and leads Claude Code to it, a page the project already keeps is left alone, a line left open reaches `wiki/status.md` with no agent call and with its links still working, and work that came after the page shows. It also runs `miki index` on a project shaped like a real one, with folders miki has no name for, a decision template numbered 000 and status written inline as `**Status:** Accepted`: every file is listed, a new file joins the list, a broken link is printed, and the wiki reads those statuses. It checks the judge's part of `miki index` with a stand-in judge, `tests/fake_judge.py`, so no model is loaded: a thing the code uses and the list leaves out is printed with its lines, a line under `## Uses` or `## Not used` settles it, `## Not used` needs a reason, only the strongest five are printed, what other projects use is looked for, a file git ignores is not read, the rest of the report runs with no judge, and `miki install` notes only a judge that answers.
- **`make e2e`** runs the same projects with Claude Code on Haiku: ingest, run again, change a fact. It needs `claude` signed in, and runs only when asked.
- **Comparing miki-kit with other wiki kits** is the job of `../wiki-challenge`, a neutral test that runs every kit on the same sample projects.
