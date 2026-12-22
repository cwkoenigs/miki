"""The saved cases of miki drift, read by a real model: who has to be named, and when nobody may be. Every decision
is made up. When it gets one wrong in use, add a case like it. Run: make cases"""

import json
import os
import re
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor

from area import TESTS, Area

CASES = json.loads((TESTS / "drift_cases.json").read_text(encoding="utf-8"))


@unittest.skipUnless(os.environ.get("MIKI_E2E"), "asks a model: run make cases")
class Cases(unittest.TestCase):
    def test_each_case(self):
        area = Area("claude")
        self.addCleanup(area.close)

        def run(numbered: tuple) -> tuple:
            number, case = numbered
            top = area.root / f"case-{number}"
            top.mkdir()
            assert area.miki("init", str(top / "wiki")).returncode == 0
            for name, text in case["projects"].items():
                adr = re.match(r"# (\d+)\.", text).group(1).zfill(3)
                (top / name / "docs/adr").mkdir(parents=True)
                (top / name / f"docs/adr/{adr}-choice.md").write_text(text, encoding="utf-8")
                area.git(top, "init", "-q", str(top / name))
                area.commit(top / name, "Start")
            listed = json.loads((top / "wiki/miki.json").read_text(encoding="utf-8"))
            listed["projects"] = {name: f"../{name}" for name in case["projects"]}
            (top / "wiki/miki.json").write_text(json.dumps(listed), encoding="utf-8")
            area.commit(top / "wiki", "List them")
            done = area.miki("drift", str(top / "wiki"))
            kept = top / "wiki/drift.json"
            return case, done, json.loads(kept.read_text(encoding="utf-8")) if kept.is_file() else {"done": False, "found": []}

        with ThreadPoolExecutor(len(CASES)) as pool:
            results = list(pool.map(run, enumerate(CASES)))
        for case, done, kept in results:
            named = sorted({name for one in kept["found"] for name in one["drift"]})
            print(f"{case['name']}: {named}", file=sys.stderr)
            with self.subTest(case["name"]):
                self.assertTrue(kept["done"], done.stdout + done.stderr)
                self.assertEqual(named, case["drift"], done.stdout + done.stderr)
                if case.get("differ"):
                    self.assertTrue(any(one["answers"] > 1 for one in kept["found"]), done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
