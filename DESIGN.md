# How miki is built

Three trees: what miki believes, how each command runs, and where everything lives. The README says how
to use miki. This page says why it has the shape it has, so that a change can be held against it.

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
│   ├── the judge                    a small trained model: it flags, it never writes
│   ├── an agent                     writes prose: one call, then its work is checked
│   └── a person                     settles what nothing else can
├── Every judgment is checked        nothing a model wrote is taken on trust
│   ├── a wiki page                  against the source it cites
│   ├── a project's Uses list        against its code, by the judge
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
│   │                                wiki/index.md, raw/docs/, tools.md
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
│   ├── copy                         templates/<type>/, with the names filled in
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
│   └── unlisted                     what the code may use and ## Uses leaves out
│       ├── listed                   ## Uses and ## Not used, name and reason
│       ├── judge                    the folder of the judge on this machine
│       ├── names                    the judge's own, then every project's Uses
│       ├── mentions                 each line of the repo that names one
│       │   ├── spellings            the ways a name is written
│       │   └── kind                 ci, container, deps, readme, tests, docs, code, config
│       ├── is_settled               on either list, or on the wiki's tools.md
│       ├── pick                     up to eight lines, the kinds taking turns
│       ├── scores                   judge.py, a program of its own, rates each line
│       ├── keep_flags               the wiki's flags.jsonl: a new flag, or how an old one was settled
│       └── print                    the five it is most sure of, two lines each
├── settle PROJECT                   settle what the judge flagged
│   ├── judged                       as unlisted reads it: no flag, no agent
│   ├── agent                        "Settle." with settle.md and every flag, one call
│   ├── judged                       again: how each was settled, what is left open
│   ├── refuse                       an agent that changed any other file
│   └── commit                       "Settle what the judge flagged", unless it is the project's to make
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
`commit` commits named paths only, and `agent` starts a model with one sentence and says whether it
finished. `starts` picks the command for it: Claude Code, or Cortex Code where there is no `claude`,
or what `MIKI_AGENT` names.

## Where everything lives

The kit's own files are in the README. These are the places it makes and keeps.

**The wiki repo** (made by `miki init`)

```text
my-wiki/
├── AGENTS.md            the rules for the wiki's agent, a copy of the kit's rules.md
├── miki.json            the projects, what the last ingest read, what stays open
├── tools.md             everyday tools no project is asked about
├── findings.jsonl       each finding, and whether the repair fixed it
├── flags.jsonl          each thing the judge flagged, and how it was settled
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

**One machine** (set up by `miki install`)

```text
~/
├── .local/bin/miki              a link to the kit's command
├── .claude/skills/miki          a link to the kit's skill
├── .miki                        one line: the wiki's folder
└── .config/miki/judge.json      the folder of the trained judge
```

**The judge** (trained in `wiki-challenge/train`, used through the kit's `judge.py`)

```text
judge-out/<name>/all/
├── the model            a BERT that reads a name and a line, and says used or only named
├── judge.json           its Python, its cut-off, how many lines it reads, other spellings
└── names.json           the names it was trained on
```
