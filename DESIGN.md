# How miki is built

Three trees: what miki believes, how each command runs, and where everything lives. Then the contract:
what each part hands the next, so a part can be replaced without reading the others. The README says how
to use miki. This page says what shape it has, so that a change can be held against it; why each choice was
made is a decision of its own, in [docs/adr/](docs/adr/).

## The belief

A fact is written once, where the work is. Everything after that is a copy made by plain code, or a
judgment that something checks.

```text
miki
├── One home, one keeper             each file has one writer, and says so
│   ├── the project's agent          the top of docs/wiki.md, status, log, notes, adr
│   ├── miki                         the Pages list, raw/, wiki/status.md, wiki/decisions.md
│   ├── the wiki's agent             wiki/index.md, wiki/<topic>.md, wiki/projects/
│   └── people                       raw/docs/, tools.md, templates/
├── Code first, a model last         each one hands on only what it cannot settle
│   ├── plain code                   copies, lists and compares: free and exact
│   ├── evidence.md                  lines that show use for certain, matched before any model
│   ├── the judge                    a small trained model: it flags, it never writes
│   ├── an agent                     writes prose: one call, then its work is checked
│   └── a person                     settles what nothing else can
├── Every judgment is checked        nothing a model wrote is taken on trust
│   ├── a wiki page                  against the source it cites
│   ├── a project's Uses list        against its code, by evidence.md and then the judge
│   ├── a thing on Uses              against a decision that names it, by plain code
│   ├── what it uses of another      against that project's committed files, as text
│   ├── a flag from the judge        against the two lines it shows, by the project's agent
│   └── the agent's answer           by the judge reading again, and by the log
├── Settled once, in writing         asked once and never again
│   ├── ## Uses and ## Not used      for one project, on its home page
│   ├── tools.md                     for every project, in the wiki
│   ├── flags.jsonl                  each flag and how it was settled: what the judge learns from
│   └── "open" in miki.json          what a repair left as it was
├── Run again, change nothing        the same command twice is safe
│   ├── put                          writes a file only when its text differs
│   ├── commit                       only miki's own paths, only when they changed
│   └── no change, no agent          a model is started only for something new
└── The project stays its own        the wiki reads a project and never runs it
    ├── only what is committed       copied into raw/, read-only
    ├── one block in AGENTS.md       between two markers, replaced whole
    └── the project's own way        by pull request where it takes changes so
```

The life of one fact, left to right:

```text
written           copied            curated            checked            settled
docs/ in a    →   raw/<project>/ →  wiki/<topic>.md →  against raw/   →   repaired, or left
project           miki sync         one agent call     miki check         open and logged
```

## The commands

Each command is one branch. A step marked `agent` starts a model; every other step is plain code.

```text
miki
├── init MAIN                        make the wiki repo
│   ├── git init
│   ├── put                          AGENTS.md from rules.md, CLAUDE.md, miki.json,
│   │                                wiki/index.md, raw/docs/, tools.md, evidence.md, practices.md
│   ├── copy                         templates/, the kit's five types, when the wiki has none
│   └── commit                       "Start the wiki"
├── install MAIN [JUDGE]             set one machine up
│   ├── link                         ~/.local/bin/miki and ~/.claude/skills/miki
│   ├── put                          ~/.miki names the wiki
│   └── with JUDGE
│       ├── scores                   the judge reads one line, to show it answers
│       └── put                      ~/.config/miki/judge.json names its folder
├── new MAIN PROJECT TYPE            make a repo and connect it
│   ├── refuse                       an unknown type, or a folder that is there
│   ├── copy                         templates/<type>/, with the names filled in: its home
│   │                                page and decision 001 say what it brings
│   ├── put                          README.md, docs/wiki.md, docs/log.md
│   ├── git init, commit             "Start <name>"
│   └── add                          as below
├── add MAIN PROJECT                 connect a repo that exists
│   ├── put, commit                  the project's name in miki.json
│   ├── stop                         by pull request, on a branch its remote has
│   ├── put, commit                  the block in AGENTS.md, from project.md, two lines in CLAUDE.md
│   ├── put, commit                  docs/status.md, then docs/log.md, when missing
│   ├── put, commit                  docs/adr/000-template.md, when the project has no template
│   ├── keep_home                    the home page, as under sync
│   └── describe                     asked once, and only of a page with no ## Uses
│       ├── agent                    writes what the project is and what it uses
│       └── commit                   "Say what the project is and uses"
├── index PROJECT                    a project's own docs, and its own check
│   ├── misplaced                    what is not where the layout has it
│   │   ├── a decision outside docs/adr/
│   │   ├── a decision with no status miki can read
│   │   └── a log or a status page that is missing
│   ├── index                        the home page
│   │   ├── list                     every file in docs/ under its folder
│   │   ├── titled                   a link above the list that names what its page dropped gets the page's title
│   │   ├── put                      the Pages list, between its two markers
│   │   └── follow                   each link, and return those that lead nowhere
│   ├── of_others                    each command of another project that project no longer has
│   ├── undecided                    each thing on ## Uses that no standing decision names
│   └── unlisted                     what the code may use and ## Uses leaves out
│       ├── listed                   ## Uses and ## Not used, name and reason
│       ├── judge                    the folder of the judge on this machine
│       ├── evident                  lines evidence.md lists: flagged at once, no judge
│       ├── names                    the judge's own, then every project's Uses
│       ├── mentions                 each line of the repo that names one, outside docs/
│       │   ├── spellings            the ways a name is written
│       │   └── kind                 ci, container, deps, readme, tests, docs, code, config
│       ├── is_settled               on either list, or on tools.md (the wiki's, or the kit's)
│       ├── pick                     up to eight lines, the kinds taking turns
│       ├── scores                   judge.py, a program of its own, rates each line
│       ├── keep_flags               the project's wiki's flags.jsonl: a new flag, or how one was settled
│       └── print                    the five it is most sure of, two lines each
├── settle PROJECT                   settle what the check flagged
│   ├── judged, undecided            as index reads them: no flag and no gap, no agent
│   ├── agent                        "Settle." with settle.md, every flag and every gap, one call
│   ├── judged, undecided            again: how each was settled, what is left open
│   ├── refuse                       an agent that changed any other file
│   └── commit                       "Settle what the check flagged", unless it is the project's to make
├── compare PROJECT                  where its documents disagree with each other
│   ├── committed, documents         its prose at HEAD, with what plain code knows: a decision's status, a log
│   ├── reader                       the command that answers with no tools
│   ├── compare.py                   a program of its own; nothing changed, nothing asked
│   │   ├── read          `agent`    what each new document states, in words that plain code looks up
│   │   ├── compare       `agent`    the statements in force, three times over; the decisions alone, three more
│   │   └── judge         `agent`    each new pair, three times: the majority decides
│   ├── print                        each pair of places, word for word
│   └── put, commit                  compared/<project>.json in the wiki, when it lists the project
├── drift MAIN                       where the projects decided the same question differently
│   ├── under                        the questions: practices.md, and each decision of the team's
│   ├── decided                      each project's decisions at HEAD: status, exceptions, which are the team's
│   ├── reader                       as under compare
│   ├── drift.py                     a program of its own; nothing changed, nothing asked
│   │   ├── read          `agent`    which questions each new record answers, in words that plain code looks up
│   │   ├── judge         `agent`    all answers to a question side by side, three times: the majority decides
│   │   └── settle                   who drifts: from the team's decision, or from most of three or more
│   ├── print                        each question, with every project's answer and its place
│   └── put, commit                  drift.json in the wiki
├── sync MAIN                        copy each project into the wiki
│   ├── for each project
│   │   ├── skip                     a branch with no docs/wiki.md
│   │   ├── keep_home
│   │   │   ├── index                the Pages list, from committed files only
│   │   │   └── commit               "List the pages in docs/", unless it is the project's to make
│   │   └── committed                docs/ and prose at HEAD, into raw/<project>/
│   ├── digest                       a hash of every file in raw/
│   ├── compare                      with what the last ingest read: the files that wait
│   └── write_open                   wiki/status.md, from each project's status page
│       └── still_open               without each line that names what the docs dropped
├── check MAIN                       compare the wiki with its sources, both ways
│   ├── a page                       states what its source does not, or cites a file that is gone
│   ├── a source                     states what no page does: the agent left it out
│   ├── a note                       that no page cites
│   ├── the index                    with no link to a project's docs, or to what is open
│   ├── a thing two projects use     with no topic page that cites them
│   └── decisions
│       ├── a status                 that cannot be read
│       ├── a number                 that two files have
│       ├── Supersedes               that names no decision, or leads back to itself
│       ├── a replaced decision      still accepted, or cited without what replaced it
│       └── a team decision          that rules out what a project uses
├── open [MAIN]                      read the wiki in the browser: this machine's own, when none is named
│   └── view.py                      a program of its own; it only reads, each page from disk as it is opened
│       ├── /                        wiki/index.md, with each project's link leading to its README
│       ├── /raw/<project>/          its README, with its documents beside it
│       ├── /<a file's path>         that file: Markdown as a page, anything else as it is
│       ├── /compared/<project>      where its documents disagree
│       ├── /drift                   where the projects decided differently
│       └── /search                  every document with the words
└── ingest MAIN                      curate what changed
    ├── put                          AGENTS.md from rules.md: changed rules, read all again
    ├── sync                         as above
    ├── check                        nothing waits and nothing is new: commit, push, stop
    ├── agent                        "Ingest." with the changed files, one call
    ├── check                        what is wrong now
    ├── agent                        "Repair." with each finding, one more call
    ├── write_decisions              wiki/decisions.md, from the ADRs
    ├── write_open                   wiki/status.md
    ├── check                        what is still wrong
    ├── log                          findings.jsonl: wrong and fixed or not, left out, the project's
    ├── put                          miki.json: what was read, and what stays open
    ├── commit                       "Ingest <projects>", with flags.jsonl
    └── publish                      push, when the wiki has a remote
```

Four helpers carry every write: `git` runs git in a repo, `put` writes a file only when it differs,
`commit` commits named paths only and stops miki when git refuses, and `agent` starts a model with one
sentence, and returns the files it changed, or nothing when it did not finish or changed a file it may not. `starts` picks the command for it: Claude Code, or Cortex Code where there is no `claude`,
or what `MIKI_AGENT` names.

## Where everything lives

The kit's own files are in the README. These are the places it makes and keeps.

**The wiki repo** (made by `miki init`)

```text
my-wiki/
├── AGENTS.md            the rules for the wiki's agent, a copy of the kit's rules.md
├── miki.json            the projects, what the last ingest read, what stays open
├── tools.md             everyday tools no project is asked about
├── evidence.md          lines that show a thing is used, for certain
├── practices.md         the questions every project has to settle, asked by miki drift
├── findings.jsonl       each finding, and whether the repair fixed it
├── flags.jsonl          each thing the check flagged, and how it was settled
├── drift.json           what each project decided, and where two of them differ
├── compared/            for each project, what its documents state and where two disagree
├── templates/           one folder for each type of new project, the kit's five to start
├── raw/                 read-only copies: written by miki, never edited
│   ├── <project>/       a project's committed docs/ and prose
│   └── docs/            documents that belong to no project
└── wiki/                what people and agents read
    ├── index.md         the way in: projects, then topics
    ├── status.md        what is open in every project, written by miki
    ├── decisions.md     every decision and its status, written by miki
    ├── projects/        one short page for each project
    └── <topic>.md       one page for each thing two projects share
```

**A project** (connected by `miki add`)

```text
my-project/
├── AGENTS.md            its own rules, with miki's block between two markers
├── CLAUDE.md            two lines that lead to the block and to the status page
└── docs/
    ├── wiki.md          the home page: what it is, ## Uses, ## Not used, then Pages
    ├── status.md        what is open right now
    ├── log.md           one line for each change to what it uses or decides
    ├── notes/           one file for each fact the code does not show
    └── adr/             one file for each decision, with its status; 000-template.md shows how
```

miki keeps its own record the same way: [docs/wiki.md](docs/wiki.md), and `miki index .` passes on it.

**One machine** (set up by `miki install`)

```text
~/
├── .local/bin/miki              a link to the kit's command
├── .claude/skills/miki          a link to the kit's skill
├── .miki                        one line: the wiki's folder, for the skill
└── .config/miki/judge.json      the folder of the trained judge
```

**The judge** (trained in `wiki-challenge/train`, used through the kit's `judge.py`)

```text
judge-out/<name>/all/
├── the model            a BERT that reads a name and a line, and says used or only named
├── judge.json           its Python, its cut-off, how many lines it reads, other spellings
└── names.json           the names it was trained on
```

## The contract

The idea has four parts. They meet at files and at three small programs, never by one part's code calling
another's. A part can be swapped for anything that keeps its side of the line it sits on.

```text
the idea
├── scaffold        makes a project in the team's shape
├── record          the project writes down what it is, uses and decides
├── judge           checks what the record says it uses against the code
└── wiki            gathers every project's record
```

```text
a scaffold  ──►  a project's repo  ──►  miki  ──►  the wiki repo
                        ▲                │
                    the agent        the judge
```

### 1. A project's repo: what a scaffold leaves and miki reads

```text
<project>/                   a git repo: miki reads only what is committed
├── AGENTS.md                miki's block between its two markers: the rules for the record
├── CLAUDE.md                two lines that lead to the block and to the status page
└── docs/
    ├── wiki.md              the home page
    │   ├── # <name>         then what the project is, in a sentence or two
    │   ├── ## Uses          - Name — what for
    │   ├── ## Not used      - Name — why it is named, and where
    │   ├── ## Key docs      links
    │   └── ## Pages         miki's own, between its two markers
    ├── status.md            ## Waiting on <name>, ## Known wrong, ## Next: one line each
    ├── log.md               - YYYY-MM-DD — what changed, and why
    ├── notes/               one fact to a file
    └── adr/NNN-name.md      # title, ## Status, then proposed, accepted, superseded or rejected
```

- **Each thing on `## Uses` has a decision that names it,** proposed or accepted. A thing no longer used comes
  off `## Uses`, and its decision is superseded.

- **A scaffold owes one thing:** a git repo. `miki add` then writes the block, the two lines, the status page,
  the log and the template for a decision.
- **A scaffold may do one more:** write `docs/wiki.md` with the name, what the project is, and `## Uses`.
  Then no agent is asked to describe the project. This is where a scaffold says what it brings.
- **miki assumes nothing else.** It never runs the project, imports it, or reads what git ignores.
- **The check:** `miki index <project>` prints each thing that breaks this shape, and exits 0 when nothing does.

### 2. The judge: lines in, scores out

```text
in    {"lines": {"<name>": ["<file>: <a line that names it>", ...]}}     on stdin
out   {"scores": {"<name>": [0 to 1 for each line]}}                     the last line it prints
```

- **The judge knows nothing of miki.** It is a program in a folder with its model, `judge.json` and `names.json`.
- **miki assumes one score for each line.** Any other answer is thrown away, and the check goes on without it.
- **Its record** is `flags.jsonl` in the project's wiki, the one its block leads to and that lists it: one line when a thing is flagged (`date`, `project`, `name`,
  `score`, `lines`) and one when it is settled (`how`). That file is what the judge is trained on next.

### 3. The agent: one request, in a repo

```text
in    one request as the last word of a command, started in the repo's folder
out   exit 0, and the file the request was about is there
```

- **Four requests:** `Describe.` in a project, `Settle.` in a project, `Ingest.` and `Repair.` in the wiki.
- **It may find, read and write files,** and nothing else. Its rules are the repo's `AGENTS.md`.
- **It works in miki's checkout of the repo** (ADR 016): a `git worktree` of the last commit, in a folder of
  its own. The whole check reads it, miki commits there, and the person's folder is fast-forwarded to that
  commit, only when it is still where the checkout was made from and git committed what the check read
  (ADR 017). Git's staged tree is recorded before commit hooks run and checked against the final commit
  and its parent. A failed check or a pull request can hand back edits only if the original branch, commit
  and all affected files still match (ADR 018).
- **It may change only the files of its request:** in a project, `docs/wiki.md`, `docs/status.md`,
  `docs/log.md` and `docs/adr/NNN-*.md` above 000, and nothing in the project's wiki; in the wiki,
  markdown pages under `wiki/`. miki compares every file before and after, by content, ignored ones too; any
  other change, a link, or an agent that fails, and nothing is written. A change in the wiki is left as it is.
- **No agent starts over a person's work:** a record file with changes not committed, and it waits.
- **miki trusts none of it:** what the agent wrote is checked by plain code, or by the judge, before a commit.

### 4. The comparison: documents in, disagreements out

```text
in    {"reader": [a command], "known": <the last record or null>, "documents": [{"file", "role", "status", "text"}]}
out   {"findings": [{"topic", "why", "a": {"file", "line", "quote"}, "b": {...}}], "notes", "calls", "record"}
```

- **compare.py knows nothing of miki,** and miki nothing of how it compares. `record` is handed back as `known`.
- **The reader** gets a request on stdin and prints its answer. It has no tools, and starts in an empty folder.
- **It flags and never writes.** A finding is two places in the project's own words. The project settles it.
- **A run that lost a request is not a pass:** what was read is kept, and the next run asks for the rest.

`drift.py` keeps the same contract across projects, and asks the reader through the same code:

```text
in    {"reader", "known", "questions": [...], "documents": [{"project", "file", "status", "text", "standard": true for the team's, "except": [files]}]}
out   {"topics": [{"topic", "by": "standard", "most" or null, "drift": [projects], "excused", "sides"}], "notes", "calls", "record"}
```

### 5. The wiki repo: what miki keeps and people read

```text
<wiki>/
├── miki.json                projects (name and folder), what was ingested, what stays open
├── templates/<type>/        what `miki new` copies: dot-x, __package__, {{name}}, {{package}}, {{purpose}}, {{date}}
├── tools.md                 ## Tools: everyday names no project is asked about
├── practices.md             ## Questions: one line for each thing every project has to settle
├── evidence.md              ## Evidence: - Name — `a piece of code`, `another`
├── raw/<project>/           a read-only copy of each project's committed docs
├── wiki/                    the pages
├── compared/<project>.json  compare.py's record
├── drift.json               drift.py's record
├── flags.jsonl              the judge's record
└── findings.jsonl           each wrong page, and whether the repair fixed it
```

- **The check:** `miki check <wiki>` prints what does not match its sources.

### Where the code broke this, and the proof

Found while writing this page, and fixed the same day, 2026-12-15:

1. **A project fresh from `miki new` failed its own check.** The judge read miki's block in `AGENTS.md`, whose
   examples name ds-next. The judge now skips the block.
2. **`miki index` wrote to a wiki that did not know the project.** It logged flags to the wiki in `~/.miki`.
   A project's wiki is now the one its block leads to, and only when that wiki lists it.
3. **A scaffold could not say what it brings.** Each of the five now writes the home page, with `## Uses`
   already true, so a new project passes `miki index` at once and no agent is asked to describe it.
4. **Nothing ran the four parts as one.** The challenge's `proof` mode does now: three projects from three
   scaffolds, code that uses one thing and only names another, then record, check, settle and ingest,
   scored against what was planted.

The first clean proof, 2026-12-15, `results/miki-kit-proof-20261215-1922-third.json` in the challenge: every
project passed its check when made and after its change, every used thing reached its Uses list and the
wiki, nothing only named was listed, the projects' tests passed, and the wiki in `~/.miki` was not written
to. Three minutes, four agent calls: one record for each project and one ingest.

**The weak part it shows is the judge.** On its own it found 1 of the 3 used things: Slack, not Snowflake
(`import snowflake.connector` scored 0.005) and not Amazon S3. The agent's record carried the run, so the
judge is a check behind the agent, not the finder. That is what to work on next, measured by this proof.

### The chain, and what checks each link

The same day the proof was made to score decisions too, and two weak links were closed: the judge's misses
(ADR 006) and decisions nobody wrote (ADR 007). Each link now has a check that is not the thing that did it.

```text
link        done by                      checked by
make        miki new, plain code         miki index on the fresh project: it passes at once
describe    the project's agent          the whole check on miki's checkout; a gap is settled before it is committed
record      the project's agent          miki index: evidence.md, the judge, a decision for each Uses line
settle      the project's agent          the whole check on miki's checkout; a finding left: nothing committed
copy        miki sync, plain code        a hash of every file in raw/
curate      the wiki's agent             miki check on miki's checkout of the wiki, against raw/ and what it
                                         stated before; one repair call; a failure is thrown away
decisions   miki, plain code             miki check: status, numbers, Supersedes, what a team rules out,
                                         and the decisions page against the ADRs
```

The clean proof with both, 2026-12-15, `results/miki-kit-proof-20261215-2009-decisions-2.json`: the check
found 3 of 3 used things before any agent ran, and flagged nothing only named; every used thing reached its
Uses list, a decision that names it, and the wiki, and each decision is on the wiki's decisions page. Four
minutes, six agent calls: three records, two settles, one ingest. The two settles are the check doing its
job: in two of three projects the record listed the new thing and wrote no decision, and `miki settle`
had the agent write it.

A clean proof shows the design working when every step behaves. An outside review, Codex on GPT-6.3-Astra,
then found where a step could misbehave and still be called done; ADR 012 records what closed them, and
`FailSafe` in the tests holds one case for each, each shown to fail on the code before it. A second review
found checks that held on the usual path and not on another; ADR 013 records those, and `SecondReview`
holds their cases. A third ran each on its failure paths, a failure followed by a retry most of all; ADR
014 makes what is checked what is committed, and `ThirdReview` holds those cases. A fourth found where a
retry could pass what the first run failed; ADR 015 gives each run one candidate commit, one rollback and
one way to read a name, and `FourthReview` checks the repos after each failure and after its retry. A fifth
found the cause under most of what was left: agents wrote in the person's folder. ADR 016 has them write
in miki's own checkout, which the check reads and miki commits, and `FifthReview` holds those cases. A
sixth found where what landed could differ from what was checked, and where the watch on the wiki could undo
a person's work; ADR 017 lands only the exact commit that was checked and never writes outside the
checkout to undo a run, and `SeventhReview` holds those cases. A seventh found that direct sync could
replace a draft, a hook could rewrite a checked commit, and a handoff could overwrite new work. ADR 018
records the fixes, including the follow-up on filters and omitted sources. `EighthReview` holds the cases.

Two things stay with the person, by choice (ADR 013). The judge does not read a thing again once the
agent put it under `## Not used`: the reason is the answer, and the diff shows it. A line `evidence.md`
lists is different: only its own `## Uses` entry, or a reason that names where it is, settles it. And a
settle may change the status page and older decisions, as those are its files; the diff shows that too.
