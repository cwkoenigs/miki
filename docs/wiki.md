# miki

One tool for a repo's docs and the team wiki: it makes a project in the team's shape, has the project's
own agent keep its record, checks that record against the code with a trained judge, and gathers every
record into one wiki. Why it is built as it is: the decisions below.

## Uses

- Claude Code — the agent miki starts at home, one request at a time (`docs/adr/008`), and what reads for `miki compare` (`docs/adr/019`)
- Cortex Code — the agent miki starts at work (`docs/adr/008`), and what reads for `miki compare` there (`docs/adr/019`)
- ModernBERT — the judge: a fine-tune that says whether a line uses a thing or only names it (`docs/adr/005`)

## Not used

- Snowflake — sample code in tests/, a comment in miki on how dotted names are read, and an idea in docs/notes
- Streamlit — the streamlit-app template's code in templates/: a project made from it uses it, not miki
- Stripe — sample code in tests/
- Amazon S3 — sample code in tests/
- GitHub — where miki's own repo is kept; miki skips `.github/` and never calls GitHub
- canon — the tests check that no template names it
- the OpenAI API — sample code in tests/
- Slack — sample code in tests/
- Redis — sample code in tests/
- Docker — miki reads a project's Dockerfile and compose files as code; it does not run Docker
- ds-next — an example of another repo in settle.md and in a docstring, and a history note in DESIGN.md

## Key docs

- [How to use it](../README.md)
- [How it is built](../DESIGN.md): the belief, each command's steps, the layout and the contract

<!-- miki:pages:start -->
## Pages

Every file in `docs/`, written by `miki index`. Do not edit this list.

- [Status](status.md)
- [Log](log.md)

### adr

- [1. One home for each fact](adr/001-one-home-for-each-fact.md) — accepted
- [2. The parts meet at files, in one command](adr/002-the-parts-meet-at-files.md) — accepted
- [3. The project is asked to keep its record](adr/003-the-project-is-asked-to-keep-its-record.md) — accepted
- [4. Plain code first, a model last](adr/004-plain-code-first-a-model-last.md) — accepted
- [5. The judge flags, and never writes](adr/005-the-judge-flags-and-never-writes.md) — accepted
- [6. Lines that name a thing for certain come before the judge](adr/006-evidence-before-the-judge.md) — accepted
- [7. Each thing a project uses has a decision that names it](adr/007-each-thing-used-has-a-decision.md) — accepted
- [8. The agent is Claude Code or Cortex Code, with one request](adr/008-the-agent-is-claude-code-or-cortex-code.md) — accepted
- [9. The scaffolds ship with miki, stripped](adr/009-scaffolds-ship-stripped.md) — accepted
- [10. Prove the whole design thin, before deepening a part](adr/010-prove-the-whole-design-thin-first.md) — accepted
- [11. A project's wiki is the one its block leads to](adr/011-a-projects-wiki-is-the-one-its-block-leads-to.md) — accepted
- [12. Every write fails safe](adr/012-every-write-fails-safe.md) — accepted
- [13. Every check holds on every path](adr/013-every-check-holds-on-every-path.md) — accepted
- [14. What is checked is what is committed](adr/014-what-is-checked-is-what-is-committed.md) — accepted
- [15. One commit, one rollback, one name](adr/015-one-commit-one-rollback-one-name.md) — accepted
- [16. Agents work in a checkout of their own](adr/016-agents-work-in-a-checkout-of-their-own.md) — accepted
- [17. What lands is what was checked](adr/017-what-lands-is-what-was-checked.md) — accepted
- [18. Check the source and destination before writing](adr/018-bug-check-before-writing.md) — accepted
- [19. A project's documents are compared with each other](adr/019-a-projects-documents-are-compared.md) — accepted
- [20. The wiki is read in a browser, from its own files](adr/020-the-wiki-is-read-in-a-browser.md) — accepted
- [21. What the projects decided is compared](adr/021-what-projects-decided-is-compared.md) — accepted

### notes

- [A possible upgrade: a judge that runs in Snowflake](notes/snowflake-judge.md)
<!-- miki:pages:end -->
