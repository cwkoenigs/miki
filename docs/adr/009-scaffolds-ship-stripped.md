# 9. The scaffolds ship with miki, stripped

## Status

accepted

## Context

The team's scaffolds lived in canon and called canon-lib. Canon was never defined, tested or written down
well enough to depend on, and a new machine with only miki could not make a project.

## Decision

miki ships five templates, `templates/<type>/`, copied into the wiki by `miki init`: python-cli,
python-package, analysis, ml-pipeline and streamlit-app. Each is plain: uv, pytest, ruff, GitLab's CI, and
its home page and decision 001 already true. No canon-lib, no blocks, no metadata. A new type is a new
folder.

## Consequences

`miki new` works on an empty machine. A richer scaffold comes back only when a proof shows it is needed
(see 010).
