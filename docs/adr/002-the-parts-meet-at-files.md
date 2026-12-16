# 2. The parts meet at files, in one command

## Status

accepted

## Context

The idea has four parts: a scaffold makes a project, the project records what it is, uses and decides, a
judge checks that record against the code, and a wiki gathers every record. The earlier attempt built
each part out on its own (canon, ds-next, Great GUI) and joined them after, and the joins never held.
The choice was between one tool and separate packages that talk through an API.

## Decision

One command, `miki`, and no part calls another's code. The parts meet at files with a written shape: a
project's `docs/`, the judge's lines in and scores out, one request to the agent, and the wiki repo. The
shapes are the contract in DESIGN.md. The judge is a separate program behind that two-line contract, so it
can be swapped without touching miki.

## Consequences

Any part can be replaced by anything that keeps its side of a file. Each part is tested by the files it
leaves. A part that needs to say more must change the contract first, in DESIGN.md.
