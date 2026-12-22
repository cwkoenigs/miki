#!/usr/bin/env python3
"""Find where the projects of one team decided the same question differently. The model reads; the code counts.

    python3 drift.py < asked.json

It knows nothing of miki. It gets decision records and a command that reads text on stdin and answers on stdout,
and prints one line of JSON last:

    in    {"reader": ["a", "command"], "known": the last record or null, "questions": ["Where secrets are kept", ...],
           "documents": [{"project": "shop", "file": "docs/adr/001-a.md", "status": "current" or null, "text": "...",
                          "standard": true for a decision that holds for every project,
                          "except": [the file of each standard this record says its project departs from]}]}
    out   {"topics": [...], "notes": [...], "calls": 0, "record": what to hand back as "known" next time}

1. Read    which of the questions each record answers, and with what, in words copied from it. Words that are not
           there: left out. The questions are given: left to choose its own, the model chose others each time.
2. Judge   all the answers to one question side by side, a few times: which are about one thing, and which of those
           chose the same. The majority decides for each two answers, and for each two projects when the replies
           point to different records. Only answers about one thing stay together.
3. Settle  by plain code, no model: a project drifts when it departs from a standard, or, where no standard speaks,
           from what more than half of at least three projects chose.

A record is read once and a pair is judged once, until a record or a question changes. Nothing changed: nothing is asked.
"""

from __future__ import annotations

import hashlib
import json
import sys

from compare import CONTEXT, EVIDENCE, JUDGES, LIMIT, STATUSES, Asking, batches, line_of, locate, rows_of

BATCH = 30_000  # bytes of records read in one request: with more, some answers were passed over
QUORUM = 3  # projects that have to have answered before what most of them chose is a norm: Clark's rule
ANSWERS = ("same", "different", "unrelated")
READ = """You are reading the decision records of one team's projects, to find how each project answered a list of questions.
Return only a JSON object like this example, with no prose and no fences:
{"documents":[{"source":1,"status":"current","answers":[
{"question":10,"answer":"Secrets are kept in the system keychain.","quote":"exact words from the source"}
]}]}
The numbered sources below are decision records.""" + EVIDENCE + """Take the sources one at a time. For each, go through every question and ask: does this record decide it for its
project, in whole or in part? A record often decides one in passing, below its title, and may answer several. List each
one it does. Leave out a question it only touches on, an option that was not chosen, and what it says of another project.
Most records of business rules, reports and screens answer none.
question: the question's number.
answer: one plain sentence saying what was chosen, with the specific tool, value or rule.
status: how the source describes itself. superseded if it says it was replaced; draft if it is proposed or not
yet accepted; otherwise current.
quote: 4 to 12 consecutive words copied exactly from where the source states the choice, so plain code can
find them. Never a credential or a personal detail.
Include every source, with an empty list when it answers none.
"""
JUDGE = """You are comparing how the projects of one team answered the same questions.
Return only a JSON object like this example, with no prose and no fences:
{"sets":[{"about":"where a program gets a password","choices":[[1,3],[2]],"why":"1 and 3 use the keychain, 2 a file."}]}
The numbered answers below are all to one question, each from a project's decision record, with the lines around it.""" + EVIDENCE + """First put together the answers that are about the same thing, so that they can be compared: one set
for each such thing. Then, inside a set, split the answers into choices.
In one choice: answers that chose the same, even in other words or with details of their own. A project that follows one
would be following the others.
In separate choices: answers that chose differently, so that someone moving between the projects would have to work another
way. Say it only when you are confident.
Every project has a product, names and files of its own. Look past those at the way of working: two projects that each
say how their own work is done are answering about the same thing, though each speaks only of itself.
Not in one set: answers about different things, or where the kind of product leaves a project no choice but its own
answer. One of them being more detailed does not make them different.
Leave out an answer that is in no set with an answer from another project. An answer is in one set at most.
about: a few words naming the thing. why: one sentence naming the choices.
If nothing can be compared, return {"sets":[]}.
"""
RULES = hashlib.sha256((READ + JUDGE).encode()).hexdigest()[:12]  # other rules: read and judged again


def key_of(side: dict) -> str:
    return json.dumps([side["project"], side["file"], side["question"], side["quote"]], ensure_ascii=False)


def pair(a: dict, b: dict) -> tuple:
    """One name for two decisions, whichever came first."""
    return tuple(sorted((key_of(a), key_of(b))))


def related(sides: list[dict], verdicts: dict[tuple, dict]) -> list[tuple[str, list[dict]]]:
    """The answers that hang together by verdicts of same or different, each group under its question."""
    of = {key_of(side): key_of(side) for side in sides}
    for (a, b), verdict in sorted(verdicts.items()):
        if verdict["answer"] in ("same", "different"):
            of = {key: of[a] if one == of[b] else one for key, one in of.items()}
    groups: dict[str, list[dict]] = {}
    for side in sides:
        groups.setdefault(of[key_of(side)], []).append(side)
    return sorted(((group[0]["question"], group) for group in groups.values() if len(group) > 1), key=lambda two: two[0].lower())


def agreed(replies: list[dict], asked: int) -> dict[tuple, dict]:
    """What most replies to one question say of two projects, though they point to different records for it: a verdict
    on the answers they point to most. Each reply gives a verdict on every two answers."""
    said: dict[tuple, list[dict]] = {}
    for reply in replies:
        found: dict[tuple, dict] = {}
        for key, verdict in reply.items():
            projects = tuple(json.loads(one)[0] for one in key)
            if projects[0] != projects[1] and verdict["answer"] != "unrelated":
                found.setdefault((verdict["answer"], *sorted(projects)), {})[key] = verdict
        for what, shown in found.items():
            said.setdefault(what, []).append(shown)
    verdicts: dict[tuple, dict] = {}
    for _, shown in sorted(said.items()):  # different comes before same
        if len(shown) * 2 > asked:
            times = {key: sum(key in one for one in shown) for one in shown for key in one}
            for key in sorted(times):
                if times[key] == max(times.values()):
                    verdicts.setdefault(key, next(one[key] for one in shown if key in one))
    return verdicts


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
    common = set.intersection(*held.values()) if held and not standards else set()
    if common and clear and sum(len(answers) > 1 for answers in held.values()) < 2:  # all chose this: what one chose besides is its own affair
        related = {n for n in related if of[n] == min(common)}
        held = {project: {min(common)} for project in held}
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


def repeats(one: dict, other: dict, later: bool) -> bool:
    """Whether one topic says nothing the other does not: a team decision is asked about by itself and by the list."""
    def says(topic: dict) -> tuple:
        return {s["file"] for s in topic["sides"] if s["standard"]}, set(topic["drift"]), set(topic["excused"])

    mine, theirs = says(one), says(other)
    return bool(mine[0]) and all(a <= b for a, b in zip(mine, theirs)) and (mine != theirs or later)


class Drift(Asking):
    workers = 6  # its requests are many and small

    def __init__(self, reader: list[str], questions: list[str], documents: list[dict], known: object) -> None:
        super().__init__(reader)
        self.questions = questions
        self.rules = hashlib.sha256(json.dumps([RULES, questions]).encode()).hexdigest()[:12]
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
        try:
            self.remember(known)
        except (KeyError, TypeError, AttributeError, ValueError):  # edited by hand: read it all again
            self.decided, self.verdicts = {}, {}

    def remember(self, known: dict | None) -> None:
        """Take from the last record what still holds. The words are looked up again, never trusted."""
        if not known or known["rules"] != self.rules:
            return
        for name, was in known["read"].items():
            if self.hashes.get(name) == was:
                rows = [dict(row, line=locate(self.docs[name]["text"], row["quote"])) for row in known["decided"][name]["rows"]]
                if known["decided"][name]["status"] in STATUSES and all(row["line"] and row["question"] in self.questions and line_of(row["decision"], 400) for row in rows):
                    self.decided[name] = {"status": known["decided"][name]["status"], "rows": rows}
        for v in known["verdicts"]:
            if v["answer"] in ANSWERS and all(isinstance(one, str) for one in (v["a"], v["b"], v["why"])):
                self.verdicts[tuple(sorted((v["a"], v["b"])))] = v

    def rows(self, request: str, rows: list, key: str) -> list[dict]:
        """One request's answer. One that could not be read is worth a second try."""
        try:
            return rows_of(self.ask(request, rows), key)
        except ValueError:
            self.calls += 1
            return rows_of(self.ask(request, rows), key)

    def read(self) -> None:
        lost = 0
        asked = READ + "Questions:\n" + "".join(f"{n}. {one}\n" for n, one in enumerate(self.questions, 1)) + "Sources (JSON):\n"

        def job(group: list[str]) -> list[dict]:
            return self.rows(asked, [{"source": n, "project": self.docs[name]["project"], "document": self.docs[name]["file"], "text": self.docs[name]["text"]}
                                           for n, name in enumerate(group, 1)], "documents")  # fmt: skip

        def took(group: list[str], rows: list[dict]) -> None:
            nonlocal lost
            for row in rows:
                n = row.get("source")
                if type(n) is not int or not 1 <= n <= len(group) or not isinstance(row.get("answers"), list):
                    continue
                doc, kept = self.docs[group[n - 1]], {}
                for one in row["answers"][:8]:
                    one = one if isinstance(one, dict) else {}
                    n_, text, line = one.get("question"), line_of(one.get("answer"), 400), locate(doc["text"], one.get("quote"))
                    if type(n_) is int and 1 <= n_ <= len(self.questions) and text and line:
                        kept.setdefault((n_, line), {"question": self.questions[n_ - 1], "decision": text, "quote": " ".join(one["quote"].split()), "line": line})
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
            self.notes.append(f"{lost} answer(s) left out, as their words are not in the record")

    def sides(self) -> list[dict]:
        """What holds now: a replaced or proposed decision is not what a project does."""
        return [dict(row, project=doc["project"], file=doc["file"], standard=bool(doc.get("standard")))
                for name, doc in self.docs.items() if self.decided.get(name, {}).get("status") == "current" for row in self.decided[name]["rows"]]  # fmt: skip

    def judge(self, pairs: dict[tuple, str], by_key: dict[str, dict]) -> None:
        """Show the reader every answer to a question at once, and take from how it sorted them a verdict on each two."""
        def seen(n: int, side: dict) -> dict:
            lines = self.docs[f"{side['project']}/{side['file']}"]["text"].split("\n")[max(0, side["line"] - 1 - CONTEXT) : side["line"] + CONTEXT]
            return {"answer": n, "project": side["project"], "document": side["file"], "chose": side["decision"], "words": side["quote"], "context": "\n".join(lines)[:2000]}

        def job(one: tuple) -> list[dict]:
            request = JUDGE + f"The question: {one[0]}\nAnswers (JSON):\n"
            return self.rows(request, [seen(n, side) for n, side in enumerate(one[1], 1)], "sets")

        votes: dict[tuple, list[dict]] = {}
        replies: dict[str, list[dict]] = {}
        times: dict[str, int] = {}

        def took(asked: tuple, sets: list[dict]) -> None:
            sides, at, whys = asked[1], {}, []
            for a, one in enumerate(sets):
                whys.append(line_of(one.get("why"), 400))
                for b, choice in enumerate(one["choices"] if isinstance(one.get("choices"), list) else []):
                    for n in choice if isinstance(choice, list) else []:
                        if type(n) is int and 1 <= n <= len(sides):
                            at.setdefault(n, (a, b))
            reply = {}
            for m, one in enumerate(sides, 1):
                for n in range(m + 1, len(sides) + 1):
                    x, y = at.get(m), at.get(n)
                    answer = "unrelated" if not x or not y or x[0] != y[0] else "same" if x == y else "different"
                    reply[pair(one, sides[n - 1])] = {"answer": answer, "why": whys[x[0]] if answer != "unrelated" else ""}
            for key, verdict in reply.items():
                votes.setdefault(key, []).append(verdict)
            replies.setdefault(asked[0], []).append(reply)

        for _ in range(2):  # three verdicts can be three different ones: such a question is asked once more
            votes.clear()
            new = sorted({name for key, name in pairs.items() if key not in self.verdicts})
            asked = [(name, [by_key[key] for key in dict.fromkeys(key for two, named in sorted(pairs.items()) if named == name for key in two)]) for name in new]
            times.update({name: times.get(name, 0) + JUDGES for name in new})
            self.each("judge", [one for one in asked for _ in range(JUDGES)], job, took)
            for key in pairs.keys() - self.verdicts.keys():
                for answer in ANSWERS:
                    same = [vote for vote in votes.get(key, []) if vote["answer"] == answer]
                    if len(same) * 2 > JUDGES:  # a majority of all that were asked, not of those that answered
                        self.verdicts[key] = {"a": key[0], "b": key[1], **same[0]}
        for name, some in replies.items():
            for key, verdict in agreed(some, times[name]).items():
                if self.verdicts.get(key, {"answer": "unrelated"})["answer"] == "unrelated":
                    self.verdicts[key] = {"a": key[0], "b": key[1], **verdict}
        left = sum(key not in self.verdicts for key in pairs)
        if left:
            self.done = False
            self.notes.append(f"{left} pair(s) of answers got no clear verdict: run this again")

    def run(self) -> dict:
        self.read()
        sides = self.sides()
        by_key = {key_of(side): side for side in sides}
        shared = {a["question"] for a in sides for b in sides if a["question"] == b["question"] and a["project"] != b["project"]}
        pairs = {pair(a, b): a["question"] for n, a in enumerate(sides) for b in sides[n + 1 :] if a["question"] == b["question"] in shared}
        self.verdicts = {key: verdict for key, verdict in self.verdicts.items() if key in pairs}
        self.judge(pairs, by_key)
        departs = {(doc["project"], file) for name, doc in self.docs.items() if self.decided.get(name, {}).get("status") == "current" for file in doc.get("except", [])}
        found = [one for one in (settle(name, group, self.verdicts, lambda *two: two in departs) for name, group in related(sides, self.verdicts)) if one]
        found = [one for n, one in enumerate(found) if not any(repeats(one, other, n > m) for m, other in enumerate(found) if m != n)]
        return {
            "topics": found, "notes": self.notes, "calls": self.calls, "decisions": len({(side["project"], side["file"]) for side in sides}),
            "record": {"rules": self.rules, "done": self.done, "read": {name: self.hashes[name] for name in sorted(self.decided)},
                       "decided": {name: self.decided[name] for name in sorted(self.decided)},
                       "verdicts": [self.verdicts[key] for key in sorted(self.verdicts)], "found": found},
        }  # fmt: skip


def main() -> int:
    asked = json.load(sys.stdin)
    try:
        answer = Drift(asked["reader"], asked["questions"], asked["documents"], asked.get("known")).run()
    except ValueError as why:
        print(why, file=sys.stderr)
        return 1
    print(json.dumps(answer, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
