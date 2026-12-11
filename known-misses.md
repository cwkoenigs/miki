# Known misses

Mistakes the challenge caught in miki-kit, and the rule that fixed each one. The rules were taken back out on 2026-12-10: the self-healing step has to catch these on its own. Each miss is a case it must pass.

## 1. A changed fact got a made-up id

- **Seen:** 2026-12-10, `full miki-kit --n 5`, step 4.
- **What happened:** p002 changed `F-002` to `F-902`. The wiki took the new text, but labelled it `F-006`, an id no source has.
- **Rule that fixed it**, in `rules.md` under Ingest: "Keep every id such as `F-001` next to its fact, copied exactly as the source has it. Never make up an id, and never reuse one for another fact."

## 2. The newcomer dropped ids when it answered

- **Seen:** 2026-12-10, the same run, step 5.
- **What happened:** the newcomer described the decisions of p002, p003 and p004 without their ids (`A-002` to `A-004`).
- **Rule that fixed it**, in the block `miki add` writes to each project's `AGENTS.md`: "When you answer from it, keep each fact's id and source."

## 3. A fact outside docs/ never reached the wiki

- **Seen:** 2026-12-10, `full miki-kit --n 5`, step 2.
- **What happened:** p004 states a fact in its `README.md` (`R-004`: `orders` is partitioned by `order_date`). `miki sync` copies only `docs/`, so the agent never read it, and the newcomer never learned it.
- **Rule that would fix it:** none yet. This is not a curation mistake but a blind spot: no rule for the agent helps when the source is never copied.
