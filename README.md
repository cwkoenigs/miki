# miki-kit

One wiki for all your projects, curated from the `docs/` folder each project already has.

```text
miki-kit/
├── miki              the command: init, add, sync, check, ingest
├── rules.md          the ingest rules, copied into the wiki as its AGENTS.md
├── known-misses.md   mistakes the challenge caught, and the rule that fixed each
├── Makefile          make test, make e2e
└── tests/
    ├── test_miki.py      fast tests with a stand-in agent
    ├── test_e2e.py       one end-to-end run with Haiku, only on request
    ├── fake_agent.py     the stand-in agent
    ├── haiku_agent.sh    Claude Code on Haiku, for the end-to-end run
    ├── area.py           copies the fixtures into a temporary folder as git repos
    └── fixtures/         two tiny projects, alpha and beta
```

## How it works

```text
my-project/docs/   →   wiki/raw/my-project/   →   wiki/wiki/   →   every project reads it
(written as work)      (a read-only copy)          (curated)
```

- A project keeps its knowledge where it already does: decisions in `docs/adr/`, findings in `docs/notes/`. miki adds one block to its `AGENTS.md`, nothing else. The project stays standalone. The block asks the project's agent to keep a pointer, `docs/wiki.md`: what the project is, the platforms, services and repos it uses, and its key docs. The ingest reads it first.
- `miki ingest` copies each project's committed `docs/`, and its other `.md` and `.rst` files such as the README (not those in hidden folders such as `.agents/`), into the wiki's `raw/`. Then it makes one agent call to curate what changed into `wiki/`.
- A document that belongs to no project, such as a news article, goes into `raw/docs/`, and the same ingest reads it.
- After the agent call, `miki ingest` checks its own work with no agent: every name in code font and every word with a digit in it, such as an id or a date, that a page states has to be in the source the page names. It also checks that a thing two or more pointers list under `## Uses` has a topic page that cites each of those projects. When a page is wrong, cites a file that is gone, or a used thing has no page, one more agent call repairs it. `miki check` prints the findings.
- Each finding is logged in the wiki's `findings.jsonl`: a wrong page, with whether the repair fixed it, or something a source states that the agent left out of the wiki, which costs no call. The log is the evidence for deciding later whether miki should learn from its fixes.

## Use it

```bash
./miki init ../my-wiki                    # make the wiki repo
./miki add ../my-wiki ../my-project       # the wiki reads the project, and the project reads the wiki
./miki ingest ../my-wiki                  # curate what changed, then commit
```

Every command can be run again. When nothing changed, it changes nothing and starts no agent.

## How to test

```bash
make test   # about 10 seconds, no model called
make e2e    # about a minute, a few calls to Haiku
```

- **`make test`** runs miki on the two projects in `tests/fixtures/`, copied into a temporary folder, with a stand-in agent set through `MIKI_AGENT`. It checks that sync copies only committed docs and prose, that one ingest makes one call, that running again changes nothing and starts no agent, that a wrong page is repaired and logged, that a used thing with no page is found and repaired, and that what the agent left out is logged without a call.
- **`make e2e`** runs the same projects with Claude Code on Haiku: ingest, run again, change a fact. It needs `claude` signed in, and runs only when asked.
- **Comparing miki-kit with other wiki kits** is the job of `../wiki-challenge`, a neutral test that runs every kit on the same sample projects.
