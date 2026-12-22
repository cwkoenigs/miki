# Status

**2026-12-16** — Review 12 approved with no critical or high findings. All 246 tests passed.
The real-agent proof caught all three planted dependencies without flagging examples. After
the final fixes, a replay verified all 18 committed documents against the wiki copies. A second
ingest started no agent and made no commit. See [ADR 018](adr/018-bug-check-before-writing.md)
for the fixes and what was verified.

These results cover sample projects. No connected projects were settled as part of this run.

## Known wrong

- The judge on its own found 1 of 3 used things in the first proof; evidence.md now finds them first. Measure the judge alone again after more training.
- A decision that only names a thing, such as an option it turned down, counts as choosing it: the check reads names, not meaning.
- One run of `miki compare` can miss a disagreement. On a real project of 128 documents, two runs over the same statements found the same four between decisions; what they found between other documents, mostly old design specs, differed.

## Next

- `miki compare` with Cortex Code is not tested.
- `miki open` shows a Mermaid diagram as its source, and shows the wiki only on the machine that holds it.
- Decisions that drift between projects are not compared yet, only the documents of one.
- Wikis connected before ADR 007 fail `miki index` until each project has a decision for each thing on `## Uses`. One `miki settle` in each project writes them.
- `cortex exec` is refused on a personal account; test miki with Cortex Code on a work account.
