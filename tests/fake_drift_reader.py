"""A stand-in for the reader, for the fast tests of miki drift. It gets a request on stdin and answers it.

It reads one kind of line, `NAME is VALUE today.`, as an answer to the question NAME, and two values are two answers.

    MIKI_TEST_READS=FILE   add the step of each request to FILE, one line per call, with the documents it read
    FAKE_VERDICTS=sdu      the judge's answers in turn: s same, d different, u unrelated, x none, . the true one
    FAKE_FAIL_STEP=STEP    exit 1 on that step: read or judge
    FAKE_INVENT=1          also decide something in words no document has
"""

import fcntl
import json
import os
import re
import sys

request = sys.stdin.read()
step = next(name for name, mark in (("read", "Sources (JSON):\n"), ("judge", "Answers (JSON):\n")) if mark in request)
rows = json.loads(request.split(" (JSON):\n", 1)[1])
with open(os.environ["MIKI_TEST_READS"], "a+", encoding="utf-8") as calls:
    fcntl.flock(calls, fcntl.LOCK_EX)  # several requests run at once
    calls.seek(0)
    turn = sum(line.startswith(step) for line in calls)
    calls.write(" ".join([step, *(f"{row['project']}/{row['document']}" for row in rows if step == "read")]) + "\n")
if os.environ.get("FAKE_FAIL_STEP") == step:
    sys.exit("not signed in")
if step == "read":
    questions = [line.split(". ", 1)[1] for line in request.split("Questions:\n", 1)[1].split("Sources (JSON)", 1)[0].splitlines()]
    answer = {"documents": [{"source": row["source"], "status": "current", "answers": [
        {"question": questions.index(m.group(1)) + 1, "answer": m.group(0), "quote": m.group(0)} for m in re.finditer(r"(\w+) is (\w+) today", row["text"]) if m.group(1) in questions
    ] + ([{"question": 1, "answer": "Invented.", "quote": "words that are not there"}] if os.environ.get("FAKE_INVENT") else [])}
        for row in rows]}  # fmt: skip
else:
    said = os.environ.get("FAKE_VERDICTS", "...")[turn % 3]
    numbers = [row["answer"] for row in rows]
    choices = {"s": [numbers], "d": [[n] for n in numbers], "u": []}.get(said, [[row["answer"] for row in rows if row["chose"] == value] for value in sorted({row["chose"] for row in rows})])
    answer = {"sets": [{"about": "it", "choices": choices, "why": "judged"}]} if said != "x" else {}
print("Here it is:\n```json\n" + json.dumps(answer) + "\n```")
