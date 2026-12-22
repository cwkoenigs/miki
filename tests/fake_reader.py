"""A stand-in for the reader, for the fast tests of miki compare. It gets a request on stdin and answers it.

It reads one kind of line, `NAME is VALUE today.`, and finds each two values one name has.

    MIKI_TEST_READS=FILE   add the step of each request to FILE, one line per call, with the documents it read
    FAKE_VERDICTS=ynn      the judge's answers in turn: y is a disagreement, n is not, x is no answer
    FAKE_FAIL_STEP=STEP    exit 1 on that step: read, compare or judge
    FAKE_QUIET=1           a comparison finds nothing
    FAKE_HEED=1            the judge says no when one document names the other
    FAKE_INVENT=1          also state something in words no document has
"""

import fcntl
import json
import os
import re
import sys

request = sys.stdin.read()
step = next(name for name, mark in (("read", "Sources (JSON):\n"), ("compare", "Statements (JSON):\n"), ("judge", "Cases (JSON):\n"))
            if mark in request)  # fmt: skip
rows = json.loads(request.split(" (JSON):\n", 1)[1])
with open(os.environ["MIKI_TEST_READS"], "a+", encoding="utf-8") as calls:
    fcntl.flock(calls, fcntl.LOCK_EX)  # several requests run at once
    calls.seek(0)
    turn = sum(line.startswith(step) for line in calls)
    calls.write(" ".join([step, *(row["document"] for row in rows if step == "read")]) + "\n")
if os.environ.get("FAKE_FAIL_STEP") == step:
    sys.exit("not signed in")
if step == "read":
    answer = {"documents": [{"source": row["source"], "status": "current", "statements": [
        {"subject": m.group(1), "statement": m.group(0), "quote": m.group(0)} for m in re.finditer(r"(\w+) is (\w+) today", row["text"])
    ] + ([{"subject": "owner", "statement": "Invented.", "quote": "words that are not there"}] if os.environ.get("FAKE_INVENT") else [])}
        for row in rows]}  # fmt: skip
elif step == "compare":
    answer = {"findings": [{"a": a["id"], "b": b["id"], "topic": a["subject"], "why": f"{a['statement']} and {b['statement']}"}
                           for a in rows for b in rows if a["id"] < b["id"] and a["subject"] == b["subject"] and a["statement"] != b["statement"]]
              + [{"a": 1, "b": 99, "topic": "none", "why": "no such statement"}, {"a": 1, "b": 1, "topic": "same", "why": "one place"}]}  # fmt: skip
    if os.environ.get("FAKE_QUIET"):
        answer = {"findings": []}
else:
    said = os.environ.get("FAKE_VERDICTS", "yyy")[turn % 3]
    answer = {"verdicts": [{"id": row["id"], "disagree": said == "y" and not (os.environ.get("FAKE_HEED") and (row["a"]["names_the_other"] or row["b"]["names_the_other"])), "why": "judged"} for row in rows if said != "x"]}
print("Here it is:\n```json\n" + json.dumps(answer) + "\n```")
