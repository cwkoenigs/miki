"""The end-to-end test: miki with Claude Code on Haiku, on the two tiny projects. It costs a few model
calls and about a minute, so it runs only on request. Run: make e2e"""

import os
import time
import unittest

from area import TESTS, Area


@unittest.skipUnless(os.environ.get("MIKI_E2E"), "runs only on request: make e2e")
class EndToEnd(unittest.TestCase):
    def setUp(self) -> None:
        self.area = Area(str(TESTS / "haiku_agent.sh"))
        self.started = time.time()

    def tearDown(self) -> None:
        print(f"\n  {len(self.area.calls())} agent call(s), {time.time() - self.started:.0f}s")
        self.area.close()

    def ingest(self) -> None:
        done = self.area.miki("ingest", str(self.area.main))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_ingest_run_again_and_change_a_fact(self):
        self.area.start()

        self.ingest()
        wiki = self.area.wiki_text()
        for kept in ("F-1", "F-2", "A-1"):
            self.assertIn(kept, wiki)
        self.assertNotIn("C-1", wiki, "release history stays out of the wiki")
        self.assertEqual([line for line in self.area.log() if line["kind"] == "wrong" and not line["fixed"]], [])

        before, calls = self.area.state(), len(self.area.calls())
        self.ingest()
        self.assertEqual(self.area.state(), before, "running again changes nothing")
        self.assertEqual(len(self.area.calls()), calls, "running again starts no agent")

        note = self.area.root / "alpha" / "docs" / "notes" / "orders.md"
        note.write_text(note.read_text(encoding="utf-8").replace("F-1", "F-3"), encoding="utf-8")
        self.area.commit(self.area.root / "alpha", "Change a fact")
        self.ingest()
        wiki = self.area.wiki_text()
        self.assertIn("F-3", wiki)
        self.assertNotIn("F-1", wiki, "the old id is gone")
        self.assertIn("F-2", wiki, "the other facts stay")


if __name__ == "__main__":
    unittest.main()
