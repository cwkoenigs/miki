# 5. The judge flags, and never writes

## Status

accepted

## Context

An LLM asked "what does this project use?" makes a confident list that is often wrong, and nothing checks
it. On projects made from the `ask` scaffold, a fine-tuned ModernBERT judge was right on 270 of 277 flags.

## Decision

The judge, a ModernBERT-base fine-tune, reads two lines of code that name a thing and scores whether the
code uses it or only names it. It flags; it never writes. The project's agent settles every flag in one
call, by the rules in settle.md, then the judge reads again. Each flag and how it was settled goes in the
wiki's `flags.jsonl`, which is what the judge is trained on next. Without a judge installed, miki says so
and checks only against evidence.md.

## Consequences

The record is checked by something that is not the thing that wrote it. The judge improves from the
team's own settled flags. The judge is 574 MB with torch, so a machine without it runs the cheaper check
only.
