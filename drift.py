#!/usr/bin/env python3
"""Find where the projects of one team decided the same question differently. The model reads; the code counts.

    python3 drift.py < asked.json

It knows nothing of miki. It gets decision records and a command that reads text on stdin and answers on stdout,
and prints one line of JSON last:

    in    {"reader": ["a", "command"], "known": the last record or null,
           "documents": [{"project": "shop", "file": "docs/adr/001-a.md", "status": "current" or null, "text": "...",
                          "standard": true for a decision that holds for every project,
                          "except": [the file of each standard this record says its project departs from]}]}
    out   {"topics": [...], "notes": [...], "calls": 0, "record": what to hand back as "known" next time}

1. List    what each record decided that another project could face too, with words copied from it. Words that are
           not there: left out.
2. Group   the decisions that answer the same question.
3. Judge   each two of them from different projects, a few times: the same answer, a different one, or not the same
           question. The majority decides.
4. Settle  by plain code, no model: a project drifts when it departs from a standard, or, where no standard speaks,
           from what more than half of at least three projects chose.

A record is read once and a pair is judged once, until a record changes. Nothing changed: nothing is asked.
"""

from __future__ import annotations

import hashlib
import json
import sys

from compare import BATCH, CONTEXT, EVIDENCE, JUDGES, LIMIT, STATUSES, Asking, batches, line_of, locate, rows_of, size_of

QUORUM = 3  # projects that have to have answered before what most of them chose is a norm: Clark's rule
ANSWERS = ("same", "different", "unrelated")
LIST = """You are listing what the projects of one team decided, to find where two of them faced the same question.
Return only a JSON object like this example, with no prose and no fences:
{"documents":[{"source":1,"status":"current","decisions":[
{"question":"where secrets are kept","decision":"Secrets are kept in the system keychain.","quote":"exact words from the source"}
]}]}
The numbered sources below are decision records.""" + EVIDENCE + """For each source, list up to 3 things it decided that a different project, with another purpose, could face too:
languages, tools, versions, platforms, storage, secrets, tests, releases, branches, naming, review, layout, how
agents work. Leave out what only makes sense inside this one project, such as its business rules, its own data
and its own screens, and options that were not chosen. Most records of business rules have none.
question: a short lowercase name for the question, in general terms, with no project's own names in it.
decision: one plain sentence saying what was chosen, with the specific tool, value or rule.
status: how the source describes itself. superseded if it says it was replaced; draft if it is proposed or not
yet accepted; otherwise current.
quote: 4 to 12 consecutive words copied exactly from where the source states the decision, so plain code can
find them. Never a credential or a personal detail.
Include every source, with an empty list when it has none.
Sources (JSON):
"""
GROUP = """You are finding where the projects of one team answered the same question.
Return only a JSON object like this example, with no prose and no fences:
{"topics":[{"topic":"Where secrets are kept","decisions":[3,17,20]}]}
The numbered decisions below were taken from the projects' decision records.""" + EVIDENCE + """Put decisions under one topic when they answer the same question, whether or not they chose the same answer.
A topic needs decisions from at least two projects. The question has to be one a person could ask both projects
and compare the answers: "which language" and not "tools" or "quality".
A decision belongs to at most one topic. Leave out every decision that fits none.
topic: a few words naming the question. If nothing can be grouped, return {"topics":[]}.
Decisions (JSON):
"""
JUDGE = """You are comparing what two projects of one team decided.
Return only a JSON object like this example, with no prose and no fences:
{"verdicts":[{"id":1,"answer":"different","why":"One keeps secrets in a file, the other in the keychain."}]}
Each numbered case below has a decision from each of two projects, with its words and the lines around them.""" + EVIDENCE + """answer is "same" when both made the same choice for the same question, even in other words or with details of their
own: a project that follows one would be following the other.
answer is "different" when both answer the same question for the same kind of thing and chose differently, so that
someone moving between the projects would have to work another way. Say it only when you are confident.
answer is "unrelated" when, read in context, they answer different questions or are about different kinds of
things, or when what the projects are explains why each needs its own answer.
why: one sentence naming both choices, or the reason they are unrelated.
Give a verdict for every id.
Cases (JSON):
"""
RULES = hashlib.sha256((LIST + GROUP + JUDGE).encode()).hexdigest()[:12]  # other rules: read and judged again


def key_of(side: dict) -> str:
    return json.dumps([side["project"], side["file"], side["quote"]], ensure_ascii=False)


def pair(a: dict, b: dict) -> tuple:
    """One name for two decisions, whichever came first."""
    return tuple(sorted((key_of(a), key_of(b))))


def settle(topic: str, sides: list[dict], verdicts: dict[tuple, dict], excepted) -> dict | None:
    """One topic: who gave which answer, and who drifts. The rule for drift is here and in no prompt.
    `excepted` says whether a project recorded that it departs from a standard's file."""
    said = {(a, b): verdicts.get(pair(sides[a], sides[b]), {}).get("answer") for a in range(len(sides)) for b in range(a + 1, len(sides))}
    of = list(range(len(sides)))  # the answer each side gave, by the first side that gave it
    for (a, b), answer in said.items():
        if answer == "same":
            of = [of[a] if one == of[b] else one for one in of]
    clear = not any(answer == "different" and of[a] == of[b] for (a, b), answer in said.items())
    related = {n for two, answer in said.items() if answer in ("same", "different") for n in two}
    held: dict[str, set] = {}
    for n in sorted(related):
        if not sides[n]["standard"]:
            held.setdefault(sides[n]["project"], set()).add(of[n])
    standards = {of[n]: sides[n]["file"] for n in sorted(related) if sides[n]["standard"]}
    if len(held) + bool(standards) < 2:
        return None
    one_answer = [next(iter(answers)) for answers in held.values() if len(answers) == 1]
    norm = next((one for one in one_answer if len(held) >= QUORUM and one_answer.count(one) * 2 > len(held)), None)
    drift, excused = [], []
    for project, answers in sorted(held.items()):
        if not clear or answers & set(standards):
            continue
        if standards:
            why = [file for file in standards.values() if excepted(project, file)]
            (excused if why else drift).append(project)
        elif norm is not None and norm not in answers:
            drift.append(project)
    order = {one: n for n, one in enumerate(dict.fromkeys(of[n] for n in sorted(related)), 1)}
    kept = sorted(related, key=lambda n: (order[of[n]], not sides[n]["standard"], sides[n]["project"]))
    why = {side: verdict["why"] for two, answer in said.items() if answer == "different"
           for verdict in [verdicts[pair(sides[two[0]], sides[two[1]])]] for side in two}  # fmt: skip
    return {
        "topic": topic, "clear": clear, "by": "standard" if standards else "most" if norm is not None else None,
        "answers": len(order), "drift": drift, "excused": excused,
        "sides": [{**{key: sides[n][key] for key in ("project", "file", "line", "quote", "decision", "standard")}, "answer": order[of[n]],
                   "why": why.get(n, "")} for n in kept],
    }  # fmt: skip


class Drift(Asking):
    def __init__(self, reader: list[str], documents: list[dict], known: object) -> None:
        super().__init__(reader)
        self.docs = {}
        for doc in documents:
            name = f"{doc['project']}/{doc['file']}"
            if len(doc["text"].encode()) > LIMIT:
                self.notes.append(f"{name} is too long to read in one request, so it was left out: split it")
            elif doc["text"].strip():
                self.docs[name] = doc
        self.hashes = {name: hashlib.sha256(json.dumps([doc.get("status"), bool(doc.get("standard")), doc["text"]]).encode()).hexdigest()
                       for name, doc in self.docs.items()}  # fmt: skip
        self.decided: dict[str, dict] = {}  # by document: how it describes itself, and what it decided
        self.verdicts: dict[tuple, dict] = {}
        self.topics: list[dict] | None = None
        self.grouped = ""  # what the topics were made from
        try:
            self.remember(known)
        except (KeyError, TypeError, AttributeError, ValueError):  # edited by hand: read it all again
            self.decided, self.verdicts, self.topics, self.grouped = {}, {}, None, ""

    def remember(self, known: dict | None) -> None:
        """Take from the last record what still holds. The words are looked up again, never trusted."""
        if not known or known["rules"] != RULES:
            return
        for name, was in known["read"].items():
            if self.hashes.get(name) == was:
                rows = [dict(row, line=locate(self.docs[name]["text"], row["quote"])) for row in known["decided"][name]["rows"]]
                if known["decided"][name]["status"] in STATUSES and all(row["line"] and line_of(row["question"], 80) and line_of(row["decision"], 400) for row in rows):
                    self.decided[name] = {"status": known["decided"][name]["status"], "rows": rows}
        for v in known["verdicts"]:
            if v["answer"] in ANSWERS and all(isinstance(one, str) for one in (v["a"], v["b"], v["why"])):
                self.verdicts[tuple(sorted((v["a"], v["b"])))] = v
        if all(isinstance(t["topic"], str) and all(isinstance(one, str) for one in t["sides"]) for t in known["topics"]):
            self.topics, self.grouped = known["topics"], known["grouped"]

    def read(self) -> None:
        lost = 0

        def job(group: list[str]) -> list[dict]:
            return rows_of(self.ask(LIST, [{"source": n, "project": self.docs[name]["project"], "document": self.docs[name]["file"], "text": self.docs[name]["text"]}
                                           for n, name in enumerate(group, 1)]), "documents")  # fmt: skip

        def took(group: list[str], rows: list[dict]) -> None:
            nonlocal lost
            for row in rows:
                n = row.get("source")
                if type(n) is not int or not 1 <= n <= len(group) or not isinstance(row.get("decisions"), list):
                    continue
                doc, kept = self.docs[group[n - 1]], {}
                for one in row["decisions"][:5]:
                    one = one if isinstance(one, dict) else {}
                    question, text, line = line_of(one.get("question"), 80), line_of(one.get("decision"), 400), locate(doc["text"], one.get("quote"))
                    if question and text and line:
                        kept.setdefault(line, {"question": question.lower(), "decision": text, "quote": " ".join(one["quote"].split()), "line": line})
                    else:
                        lost += 1
                status = doc.get("status") or (row.get("status") if row.get("status") in STATUSES else "current")
                self.decided[group[n - 1]] = {"status": status, "rows": list(kept.values())}

        unread = [name for name in self.docs if name not in self.decided]
        self.each("read", batches(unread, BATCH, lambda name: len(self.docs[name]["text"].encode())), job, took)
        missed = [name for name in unread if name not in self.decided]
        if self.docs and len(missed) == len(self.docs):
            raise ValueError(self.notes[-1] if self.notes else "no decision could be read")
        if missed:
            self.done = False
            self.notes.append(f"not read, so not compared: {', '.join(missed)}")
        if lost:
            self.notes.append(f"{lost} decision(s) left out, as their words are not in the record")

    def sides(self) -> list[dict]:
        """What holds now: a replaced or proposed decision is not what a project does."""
        return [dict(row, project=doc["project"], file=doc["file"], standard=bool(doc.get("standard")))
                for name, doc in self.docs.items() if self.decided.get(name, {}).get("status") == "current" for row in self.decided[name]["rows"]]  # fmt: skip

    def group(self, sides: list[dict]) -> None:
        now = hashlib.sha256(json.dumps(sorted(map(key_of, sides))).encode()).hexdigest()
        if self.topics is not None and self.grouped == now:
            return
        asked = sorted(sides, key=lambda s: (s["question"], s["project"], s["file"], s["line"]))
        rows = [{"id": n, "project": s["project"], "question": s["question"], "decision": s["decision"]} for n, s in enumerate(asked, 1)]
        if size_of(rows) > LIMIT:
            raise ValueError("there are too many decisions to group in one request")
        topics, used = [], set()

        def took(_: list, answer: list[dict]) -> None:
            for row in answer:
                name, numbers = line_of(row.get("topic"), 120), row.get("decisions") if isinstance(row.get("decisions"), list) else []
                numbers = [n for n in dict.fromkeys(numbers) if type(n) is int and 1 <= n <= len(asked) and n not in used]
                if name and len({asked[n - 1]["project"] for n in numbers}) > 1:
                    used.update(numbers)
                    topics.append({"topic": name, "sides": [key_of(asked[n - 1]) for n in sorted(numbers)]})

        ran = self.done
        if len({s["project"] for s in sides}) > 1:
            self.done = True
            self.each("group", [rows], lambda group: rows_of(self.ask(GROUP, group), "topics"), took)
            if not self.done:
                self.topics, self.grouped = [], ""  # asked again next time
                return
        self.done, self.topics, self.grouped = ran, sorted(topics, key=lambda t: t["topic"].lower()), now

    def judge(self, pairs: dict[tuple, tuple]) -> None:
        def seen(side: dict) -> dict:
            lines = self.docs[f"{side['project']}/{side['file']}"]["text"].split("\n")[max(0, side["line"] - 1 - CONTEXT) : side["line"] + CONTEXT]
            return {"project": side["project"], "document": side["file"], "decision": side["decision"], "words": side["quote"], "context": "\n".join(lines)[:4000]}

        def case(one: tuple) -> dict:
            return {"topic": one[2], "a": seen(one[0]), "b": seen(one[1])}

        def job(group: list[tuple]) -> list[dict]:
            return rows_of(self.ask(JUDGE, [{"id": n, **case(one)} for n, one in enumerate(group, 1)]), "verdicts")

        votes: dict[tuple, list[dict]] = {}

        def took(group: list[tuple], rows: list[dict]) -> None:
            given = {row["id"]: row for row in rows if type(row.get("id")) is int and 1 <= row["id"] <= len(group) and row.get("answer") in ANSWERS}
            for n, row in given.items():
                votes.setdefault(pair(*group[n - 1][:2]), []).append({"answer": row["answer"], "why": line_of(row.get("why"), 400)})

        new = [one for key, one in sorted(pairs.items()) if key not in self.verdicts]
        self.each("judge", [group for group in batches(new, BATCH, lambda one: size_of(case(one))) for _ in range(JUDGES)], job, took)
        for (a, b), given in votes.items():
            for answer in ANSWERS:
                same = [vote for vote in given if vote["answer"] == answer]
                if len(same) * 2 > JUDGES:  # a majority of all that were asked, not of those that answered
                    self.verdicts[a, b] = {"a": a, "b": b, **same[0]}
        left = sum(key not in self.verdicts for key in pairs)
        if left:
            self.done = False
            self.notes.append(f"{left} pair(s) of decisions got no clear answer: run this again")

    def run(self) -> dict:
        self.read()
        sides = self.sides()
        self.group(sides)
        by_key = {key_of(side): side for side in sides}
        groups = [(t["topic"], [by_key[key] for key in t["sides"] if key in by_key]) for t in self.topics]
        pairs = {pair(a, b): (a, b, name) for name, group in groups for n, a in enumerate(group) for b in group[n + 1 :] if a["project"] != b["project"]}
        self.judge(pairs)
        self.verdicts = {key: verdict for key, verdict in self.verdicts.items() if key[0] in by_key and key[1] in by_key}
        departs = {(doc["project"], file) for name, doc in self.docs.items() if self.decided.get(name, {}).get("status") == "current" for file in doc.get("except", [])}
        found = [one for one in (settle(name, group, self.verdicts, lambda *two: two in departs) for name, group in groups) if one]
        return {
            "topics": found, "notes": self.notes, "calls": self.calls, "decisions": len(sides),
            "record": {"rules": RULES, "done": self.done, "read": {name: self.hashes[name] for name in sorted(self.decided)},
                       "decided": {name: self.decided[name] for name in sorted(self.decided)}, "grouped": self.grouped, "topics": self.topics,
                       "verdicts": [self.verdicts[key] for key in sorted(self.verdicts)], "found": found},
        }  # fmt: skip


def main() -> int:
    asked = json.load(sys.stdin)
    try:
        answer = Drift(asked["reader"], asked["documents"], asked.get("known")).run()
    except ValueError as why:
        print(why, file=sys.stderr)
        return 1
    print(json.dumps(answer, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
