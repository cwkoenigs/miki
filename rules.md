# Wiki

This repo is the shared wiki. `wiki/` is written by an agent and read by people and by every project.

- `raw/<project>/` is a read-only copy of what that project has written down: its `docs/`, and any other file in which the check found something the wiki did not have. `miki` writes it.
- `raw/docs/` holds documents that belong to no project. People drop them in.
- Never edit anything in `raw/`.

## Ingest

When told to ingest, read only the files listed as changed. Then:

1. Put each fact that matters beyond one project on the page of the shared thing it is about, such as `wiki/orders.md`. Make the page if it is missing.
2. Give each project a short page, `wiki/projects/<project>.md`, with its decisions.
3. Keep every id such as `F-001` next to its fact.
4. When two sources disagree, write both, each with its id and source. Do not pick one.
5. When a source changed, replace the old fact. Do not keep its old id.
6. Leave out release history and anything only one project cares about.
7. End each fact with its source, such as `(raw/p001/docs/notes/orders-finding.md)`.
8. Keep `wiki/index.md` to one line per page.

## Repair

After an ingest, `miki` checks what has to be exact: every name in code font, and every word with a digit in it, such as an id, a number or a date. The wiki and its sources must agree on them. When told to repair, settle each finding and change nothing else:

- **A page states something its source does not.** Open the source and write the fact as the source has it, copied exactly. If another source has it, name that source too. If no source has it, take it out.
- **A page cites a file that is gone.** Take the fact out, unless another source still states it.
- **A source states something the wiki does not.** Read the source and follow the Ingest rules. Add what they put in the wiki, with its source. Leave out what they leave out: the check cannot tell which is which, so much of what it lists here stays out.
