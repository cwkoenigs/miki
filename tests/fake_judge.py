#!/usr/bin/env python3
"""Stands in for the Python that runs miki's judge, so the fast tests load no model. It is given
judge.py and the judge's folder, as the real one is, and reads the same request. A line that says
"not" only names the thing; any other line shows it used."""

import json
import os
import sys

asked = json.load(sys.stdin)["lines"]
if os.environ.get("FAKE_JUDGE_BAD"):  # a judge that answers out of range
    print(json.dumps({"scores": {name: [2.0 for _ in lines] for name, lines in asked.items()}}))
    sys.exit(0)
print(json.dumps({"scores": {name: [0.1 if " not " in f" {line.lower()} " else 0.9 for line in lines] for name, lines in asked.items()}}))
