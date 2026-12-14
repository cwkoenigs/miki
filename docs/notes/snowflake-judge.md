# A possible upgrade: a judge that runs in Snowflake

Written 2026-12-14. Nothing here is built or decided.

## The idea

The judge answers one question for `miki index`: do these lines show the project using a thing, or only naming it? Today it is a fine-tuned ModernBERT-base that runs on the Mac. A team that already has Snowflake could run the judge there instead, so nobody needs the 574 MB model, torch or a download from Hugging Face on their machine.

Without any judge, `miki index` skips that one check and says so. Everything else in miki runs.

## The choices, cheapest first

The prices are rough. They come from other people's summaries of Snowflake's Service Consumption Table, read on 2026-12-14, and those summaries disagree. Check the table before budgeting.

1. **The BERT on the Mac.** Free. What miki has now.
2. **The BERT hosted in Snowflake's Model Registry.** It holds a Hugging Face text classifier and returns a label and a score, which is what miki expects. No charge per token, only the compute while it runs.
3. **`AI_EMBED` and a small classifier.** `AI_EMBED` turns each snippet into numbers for about 0.05 credits per million tokens, input only. A small classifier trained on the labelled lines says used or not. About a cent for a thousand snippets. It needs labelled lines, as the BERT does; the 50 public repos already give them.
4. **`AI_COMPLETE` with a small open model.** A few hundredths of a credit per million tokens for the smallest models. How well a small model answers this question is not tested.
5. **`AI_CLASSIFY` or `AI_FILTER`.** About 1.4 to 1.6 credits per million tokens. The labels, the task description and the examples are billed again on every row. About one to two dollars for a thousand snippets. The only choice that needs no labelled lines.

## What would be different from today

- **A label, not a score.** `AI_CLASSIFY` and `AI_FILTER` return a label. miki ranks what it flags by score and prints the strongest five, so it would rank by how many of a thing's snippets were labelled as used.
- **A connection.** `miki index` runs offline in seconds. A Snowflake judge needs a sign-in and a network call.
- **Lines of code leave the machine.** They go to the team's own Snowflake account. Whether that is allowed is the team's call.
- **Little is sent.** A name already under `## Uses` or `## Not used` is settled and never judged, so a settled project sends close to nothing.

## What would change in miki

The judge is already a separate program: `judge.py` reads `{"lines": {name: [line, ...]}}` and prints `{"scores": {name: [0 to 1, ...]}}`. miki always runs that one file. A Snowflake judge would be a second program with the same input and output, and `judge.json` would name which one to run.

## The order that fits the design

Start with `AI_CLASSIFY`, since it needs no training. Each flag an agent settles is a checked answer. Train the BERT on those answers, host it as in choice 2 or run it on the Mac, and switch when it scores as well. The cost per call then goes away, which is what the judge is for.

## What this does not touch

The judge is not where miki's cost is. The agent calls are: settling flags, and writing the wiki's pages on each ingest. No Snowflake function replaces those as they are. `AI_COMPLETE` could settle flags in one plain call instead of an agent session, but that is a redesign of `miki settle`.

## Sources

- [AI_CLASSIFY](https://docs.snowflake.com/en/sql-reference/functions/ai_classify)
- [Cost considerations for Cortex AI Functions](https://docs.snowflake.com/en/user-guide/snowflake-cortex/aisql-cost)
- [Snowflake AI pricing](https://docs.snowflake.com/en/user-guide/snowflake-cortex/pricing)
- [Hugging Face pipeline in the Model Registry](https://docs.snowflake.com/en/developer-guide/snowflake-ml/model-registry/built-in-models/hugging-face)
