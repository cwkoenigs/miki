"""The saved cases of miki compare, read by a real model: the disagreements it has to catch, and the near
misses it has to leave alone. Every document is made up. When it gets one wrong in use, add a case like it.
Run: make cases"""

import json
import os
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor

from area import TESTS, Area

CASES = json.loads((TESTS / "compare_cases.json").read_text(encoding="utf-8"))


@unittest.skipUnless(os.environ.get("MIKI_E2E"), "asks a model: run make cases")
class Cases(unittest.TestCase):
    def test_each_case(self):
        area = Area("claude")
        self.addCleanup(area.close)

        def run(numbered: tuple) -> tuple:
            number, case = numbered
            project = area.root / f"case-{number}"
            for rel, text in case["documents"].items():
                (project / rel).parent.mkdir(parents=True, exist_ok=True)
                (project / rel).write_text(text, encoding="utf-8")
            area.git(project.parent, "init", "-q", str(project))
            area.commit(project, "Start")
            return case, area.miki("compare", str(project))

        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(run, enumerate(CASES)))
        for case, done in results:
            print(f"{'catch' if case['disagree'] else 'leave'}: {case['name']}: exit {done.returncode}", file=sys.stderr)
            with self.subTest(case["name"]):
                self.assertEqual(done.returncode, 1 if case["disagree"] else 0, done.stdout + done.stderr)
                self.assertNotIn("did not finish", done.stdout)
                for rel in case["disagree"] or ():
                    self.assertIn(f"   {rel}:", done.stdout)


if __name__ == "__main__":
    unittest.main()
