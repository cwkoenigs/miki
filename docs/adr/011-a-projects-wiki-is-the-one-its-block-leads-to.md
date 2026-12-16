# 11. A project's wiki is the one its block leads to

## Status

accepted

## Context

`miki index` once logged a scratch project's flags into the real wiki, because it took the wiki from
`~/.miki`, the machine's default.

## Decision

A project belongs to the wiki its `AGENTS.md` block names, and only when that wiki's `miki.json` lists it.
A project no wiki lists writes to no wiki.

## Consequences

Tests and scratch projects never touch a real wiki. A person's private wiki and a team's can sit on one
machine.
