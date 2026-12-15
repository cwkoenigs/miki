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

## 4. An id a project dropped stayed in the wiki

- **Seen:** 2026-12-15, `upkeep miki-kit --n 10`, rounds 2 and 9.
- **What happened:** a project's note changed its id (`F-005` became `F-909`). The project's home page kept the old id in a link under `## Key docs`, so the wiki wrote both ids. The project's agent also wrote status lines asking which id was right, because the wiki, which it had not been copied to yet, still had the old one. Those lines stayed on `wiki/status.md` after the wiki caught up.
- **What fixed it:** two things. `miki index` now gives such a link its page's title, with no agent. And the block in each project's `AGENTS.md` says a fact is kept in one doc, the home page and the wiki only repeat it, and when they differ the doc is right and no status line is written.
- **And for a quiet project:** another project's status line can name the thing that was dropped, and that project may have no session for weeks. `miki sync` and `miki ingest` now leave such a line off `wiki/status.md`, with no agent, and say how many were left out: a line that names an id or a file the docs stated once and state no more.
- **Also fixed, in the challenge:** its sample projects disagreed with themselves in three places, and agents were right to flag each. See wiki-challenge commit "Make the sample projects agree with themselves".
