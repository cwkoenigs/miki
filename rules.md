# Wiki

This repo is the shared wiki. `wiki/` is written by an agent and read by people and by every project.

- `raw/<project>/` is a read-only copy of what that project has written down: its `docs/`, and every other `.md` and `.rst` file it has committed, except `AGENTS.md`, `CLAUDE.md` and files in hidden folders such as `.agents/`. `miki` writes it.
- `raw/docs/` holds documents that belong to no project. People drop them in.
- Never edit anything in `raw/`.
- `wiki/decisions.md` lists every decision in `raw/<project>/docs/adr/`, its status and what replaced it. `miki` writes it from the ADRs. Never edit it.
- `wiki/status.md` lists what is open in every project, copied from each `raw/<project>/docs/status.md`. `miki` writes it. Never edit it.

## Ingest

When told to ingest, read only the files listed as changed. Read a project's home page, `raw/<project>/docs/wiki.md`, first: it says what the project is and what it uses, and lists every file in its `docs/`. A project's `docs/` is a wiki of its own, and people reach it from here. Then:

1. Put each fact that matters beyond one project on the page of the shared thing it is about, such as `wiki/orders.md`. Make the page if it is missing.
   A thing that two or more pointers list under `## Uses` gets such a page, which says what each project uses it for and cites each project. A thing only one project uses is one line on that project's page, not a page of its own.
2. Give each project a short page, `wiki/projects/<project>.md`: what it is in two sentences, a link to its own docs, `[docs](../../raw/<project>/docs/wiki.md)`, what it uses with a link to each topic page, and its decisions. Do not retell the project's docs there: they are one click away, and a second telling can only drift from them. A decision another one replaced is cited only together with the one that replaced it, as `wiki/decisions.md` shows. Decisions of the project `team` hold for every project.
3. When a source gives a fact an id, such as `F-001`, keep it next to the fact. Never make up an id.
4. When two sources disagree, write both, each with its source. Do not pick one.
5. When a source changed, replace the old fact. Do not keep its old id.
6. Leave out release history and anything only one project cares about. Leave out what a project's `docs/status.md` says too: what is open changes daily, and `wiki/status.md` already shows it. Never leave out a file in `docs/notes/`: put its facts on the page of the thing they are about, such as a data store or a service, or, when they are about nothing shared, say in one line on the project's page what the note is about, and cite the note.
7. End each fact with its source, such as `(raw/p001/docs/notes/orders-finding.md)`.
8. Keep `wiki/index.md` in two sections, `## Projects` first and then `## Topics`, with one line per page: a link and what the page is about. On each project's line, also link the project's own docs: `[docs](../raw/<project>/docs/wiki.md)`. End the index with two links: `[What is open](status.md)` and `decisions.md`.

## Repair

After an ingest, `miki` checks what has to be exact: every name in code font, and every word with a digit in it, such as an id, a number or a date. A page must agree with the source it names. When told to repair, settle each finding and change nothing else:

- **A page states something its source does not.** Open the source and write the fact as the source has it, copied exactly. If another source has it, name that source too. If no source has it, take it out.
- **A source states what the wiki stated before and does not now.** A page dropped a fact its source still has: put it back, as the source has it, and cite the source.
- **A page cites a file that is gone.** Take the fact out, unless another source still states it.
- **A page states something and cites no source.** Find the source that states it, copy the fact as the source has it and cite the source. If no source has it, take it out.
- **A page cites a decision that another one replaced.** Say it was replaced and cite the decision that replaced it, or take the old one out.
- **A note that no wiki page cites.** Put the note's facts on the page of the thing they are about, or, when they are about nothing shared, say in one line on the project's page what the note is about. Cite the note.
- **The index has no link to a project's docs.** On that project's line under `## Projects` in `wiki/index.md`, add `[docs](../raw/<project>/docs/wiki.md)`.
- **A project has no page.** Write `wiki/projects/<project>.md` as the Ingest rules say, and link it from its line under `## Projects` in `wiki/index.md`.
- **The index has no link to a project's page.** On that project's line under `## Projects` in `wiki/index.md`, link `projects/<project>.md`.
- **The index has no link to `wiki/decisions.md`.** At the end of `wiki/index.md`, add `[Decisions](decisions.md)`.
- **The index has no link to `wiki/status.md`.** At the end of `wiki/index.md`, beside the link to `decisions.md`, add `[What is open](status.md)`.
- **A project uses something another project also uses, and no topic page covers it for that project.** On the page of that thing, add what the project uses it for, citing the project's pointer or the doc that says so. Make the page if it is missing.
