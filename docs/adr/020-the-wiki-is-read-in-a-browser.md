# 20. The wiki is read in a browser, from its own files

## Status

accepted

## Context

The wiki is Markdown in a git repo. An agent reads that well and a person does not: seven projects are hundreds
of files, and to read one project's README and decisions a person had to know the folders of `raw/`. Team
Knowledge, the tool miki takes over from, had a site, built by a generator with packages of its own.

## Decision

`miki open` shows the wiki in the browser, by a program of its own, `view.py`, with nothing to install and
nothing to build. A project opens on its README, with all its documents beside it: what a project wrote
comes first, and what the wiki says about it is one link away.

It only reads. There is no button that changes a page, accepts one or marks one as reviewed: a document is
changed in its project, and the wiki follows.

An address is a file's path in the wiki repo, so a link in a document leads where its author meant. A page is
read from disk when it is opened, so there is no second copy that can be out of date.

It answers this machine only. A document is escaped before it is shown, and no page may run a script, so a
document that came from elsewhere can do nothing to the reader. Reading fetches nothing from the web: a picture
kept there is a link.

## Consequences

`view.py` reads Markdown with code of its own: the parts the projects use, not every corner of the format.
Diagrams in Mermaid show as their source. A link to a file the wiki does not copy, such as code, shows as text
that says so. The page is as new as the last `miki sync` or `miki ingest`, and says the date.
Sharing the wiki with someone who has no copy of the repo is not decided here.
