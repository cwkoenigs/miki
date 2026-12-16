# 10. Prove the whole design thin, before deepening a part

## Status

accepted

## Context

Building each part all the way through before connecting them left too much code to test, and the
joins broken.

## Decision

A new idea starts as the smallest thing that runs through every step on sample projects with a known
answer: make, change, record, check, settle, ingest. The test bench's proof mode does that on three
projects from three scaffolds, each with code that uses one thing and only names another, and scores the
result. A part is deepened only when that proof shows it is the weak one.

## Consequences

Every change to miki is held against one run of the whole design, about four minutes. Code the proof does
not need is not written.
