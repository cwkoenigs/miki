# miki-kit

One wiki for all your projects, curated from the `docs/` folder each project already has.

```text
miki-kit/
├── miki          the command: init, add, sync, check, ingest
├── rules.md      the ingest rules, copied into the wiki as its AGENTS.md
└── known-misses.md   mistakes the challenge caught, and the rule that fixed each
```

## How it works

```text
my-project/docs/   →   wiki/raw/my-project/   →   wiki/wiki/   →   every project reads it
(written as work)      (a read-only copy)          (curated)
```

- A project keeps its knowledge where it already does: decisions in `docs/adr/`, findings in `docs/notes/`. miki adds one block to its `AGENTS.md`, nothing else. The project stays standalone.
- `miki ingest` copies each project's committed `docs/` into the wiki's `raw/`, then makes one agent call to curate what changed into `wiki/`.
- A document that belongs to no project, such as a news article, goes into `raw/docs/`, and the same ingest reads it.
- After the agent call, `miki ingest` checks its own work with no agent: every name in code font and every word with a digit in it, such as an id or a date, that a page states has to be in the source the page names, and every one a project states, in `docs/` or outside it, has to be in the wiki. When the check finds something, one more agent call repairs it, and `miki check` prints the findings.
- Each finding is logged in the wiki's `findings.jsonl`, with whether the repair changed the wiki and whether the finding is gone. It is the evidence for deciding later whether miki should learn from its fixes.

## Use it

```bash
./miki init ../my-wiki                    # make the wiki repo
./miki add ../my-wiki ../my-project       # the wiki reads the project, and the project reads the wiki
./miki ingest ../my-wiki                  # curate what changed, then commit
```

Every command can be run again. When nothing changed, it changes nothing and starts no agent.
