"""Fast tests of miki compare, with a stand-in for the reader. No model is called. Run: make test"""

import json
import sys
import unittest

from area import TESTS, Area

FAKE = f"{sys.executable} {TESTS / 'fake_reader.py'}"


class Compare(unittest.TestCase):
    def setUp(self) -> None:
        self.area = Area(f"{sys.executable} {TESTS / 'fake_agent.py'}")
        self.addCleanup(self.area.close)
        self.alpha = self.area.root / "alpha"
        self.reads = self.area.root / "reads.txt"
        self.kept = self.area.main / "compared" / "alpha.json"
        self.area.start()
        self.write("docs/plan.md", "# Plan\n\nThe barn is red today.\n")
        self.write("docs/guide.md", "# Guide\n\nHere the **barn** is blue today.\n")
        self.area.commit(self.alpha, "Two colours")

    def write(self, rel: str, text: str) -> None:
        (self.alpha / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.alpha / rel).write_text(text, encoding="utf-8")

    def compare(self, code: int, **env: str) -> str:
        self.reads.unlink(missing_ok=True)
        done = self.area.miki("compare", str(self.alpha), **{"MIKI_READER": FAKE, "MIKI_TEST_READS": str(self.reads), **env})
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout

    def steps(self) -> list[str]:
        return [line.split()[0] for line in self.reads.read_text(encoding="utf-8").splitlines()] if self.reads.is_file() else []

    def test_a_disagreement_is_two_places_word_for_word(self):
        self.write("docs/guide.md", "# Guide\n\nHere the barn is blue today.\n")
        self.area.commit(self.alpha, "Plain words")
        before = self.area.head(self.alpha)
        said = self.compare(1, FAKE_INVENT="1")
        self.assertIn('   docs/guide.md:3: "barn is blue today"\n   docs/plan.md:3: "barn is red today"\n', said)
        self.assertIn("1 disagreement found", said)
        self.assertIn("words are not in the document", said)
        self.assertNotIn("Invented", self.kept.read_text(encoding="utf-8"))
        self.assertEqual(sorted(self.steps()), ["compare"] * 3 + ["judge"] * 3 + ["read"])
        self.assertEqual(self.area.head(self.alpha), before)  # it flags, and never writes in the project
        self.assertEqual(self.area.git(self.alpha, "status", "--porcelain"), "")
        self.assertEqual(self.area.git(self.area.main, "log", "-1", "--format=%s").strip(), "Compare the documents of alpha")
        self.assertEqual(self.area.git(self.area.main, "status", "--porcelain"), "")

    def settled(self) -> None:
        self.write("docs/guide.md", "# Guide\n\nHere the barn is blue today.\n")
        self.area.commit(self.alpha, "Plain words")
        self.compare(1)

    def test_a_second_run_asks_nothing_and_changes_nothing(self):
        self.settled()
        before = self.area.state()
        said = self.compare(1, FAKE_FAIL_STEP="read")
        self.assertIn("1 disagreement found", said)
        self.assertIn("nothing was asked", said)
        self.assertEqual(self.steps(), [])
        self.assertEqual(self.area.state(), before)

    def test_only_a_changed_document_is_read_again_and_a_finding_is_not_lost(self):
        self.settled()
        self.write("docs/other.md", "# Other\n\nThe gate is open today.\n")
        self.area.commit(self.alpha, "Another page")
        said = self.compare(1, FAKE_QUIET="1")  # this time the comparison misses it
        self.assertIn("1 disagreement found", said)
        read = [line for line in self.reads.read_text(encoding="utf-8").splitlines() if line.startswith("read")]
        self.assertEqual(len(read), 1)
        self.assertIn("docs/other.md", read[0])
        self.assertNotIn("docs/plan.md", read[0])

    def test_a_corrected_document_closes_the_finding(self):
        self.settled()
        self.write("docs/guide.md", "# Guide\n\nHere the barn is red today.\n")
        self.area.commit(self.alpha, "Correct the guide")
        self.assertIn("no disagreement found", self.compare(0))

    def test_a_decision_marked_replaced_is_not_compared_and_one_not_marked_is(self):
        def decision(number: int, status: str, colour: str) -> None:
            self.write(f"docs/adr/{number:04d}-barn.md", f"# {number}. Barn\n\n## Status\n\n{status}\n\n## Decision\n\nThe barn is {colour} today.\n")

        (self.alpha / "docs/plan.md").unlink()
        (self.alpha / "docs/guide.md").unlink()
        decision(8, "accepted", "green")
        decision(9, "accepted", "white")
        self.area.commit(self.alpha, "Two decisions")
        self.assertIn("docs/adr/0008-barn.md:9", self.compare(1))
        decision(8, "superseded by ADR-009", "green")
        self.area.commit(self.alpha, "Mark the first")
        self.assertIn("no disagreement found", self.compare(0))

    def test_the_decisions_are_also_compared_alone_and_the_judge_sees_where_one_names_the_other(self):
        far = "\n" * 40
        self.write("docs/adr/008-barn.md", f"# 8. Barn\n\n## Status\n\naccepted\n\nThe barn is green today.\n{far}Painted over: ADR-009.\n")
        self.write("docs/adr/009-paint.md", "# 9. Paint\n\n## Status\n\naccepted\n\nThe barn is white today.\n")
        self.area.commit(self.alpha, "Two decisions among other documents")
        said = self.compare(1, FAKE_HEED="1")
        self.assertEqual(self.steps().count("compare"), 6)
        self.assertNotIn("green today\"\n   docs/adr/009-paint.md", said)  # the first says, far below, what replaced it
        self.assertIn("docs/plan.md", said)

    def test_a_log_is_a_record_and_the_list_of_pages_is_a_copy(self):
        (self.alpha / "docs/guide.md").unlink()
        self.write("docs/log.md", "# Log\n\n- The barn is blue today.\n")
        self.area.commit(self.alpha, "Only a log says blue")
        self.assertIn("no disagreement found", self.compare(0))

    def test_a_design_handoff_is_a_record_and_another_design_page_is_not(self):
        (self.alpha / "docs/guide.md").unlink()
        self.write("design/design_handoff_barn_v2/README.md", "# Handoff\n\nThe barn is blue today.\n")
        self.write("docs/Design-Handoff/barn.md", "# Handoff\n\nThe barn is blue today.\n")
        self.area.commit(self.alpha, "Only the handoffs say blue")
        self.assertIn("no disagreement found", self.compare(0))
        self.write("design/barn.md", "# Barn\n\nThe barn is blue today.\n")
        self.area.commit(self.alpha, "A design page says blue")
        self.assertIn("design/barn.md:3", self.compare(1))

    def test_the_majority_of_verdicts_decides(self):
        self.write("docs/guide.md", "# Guide\n\nHere the barn is blue today.\n")
        self.area.commit(self.alpha, "Plain words")
        self.assertIn("no disagreement found", self.compare(0, FAKE_VERDICTS="nny"))
        self.kept.unlink()
        self.area.commit(self.area.main, "Forget")
        self.assertIn("1 disagreement found", self.compare(1, FAKE_VERDICTS="yny"))

    def test_a_run_that_did_not_finish_never_passes(self):
        self.write("docs/guide.md", "# Guide\n\nHere the barn is blue today.\n")
        self.area.commit(self.alpha, "Plain words")
        said = self.compare(1, FAKE_FAIL_STEP="judge")
        self.assertIn("did not finish", said)
        self.assertIn("not signed in", said)
        self.assertIn("did not finish", self.compare(1, FAKE_VERDICTS="yxx"))  # one answer of three is no majority
        self.assertEqual([step for step in self.steps() if step == "read"], [])  # what was read is kept
        self.assertIn("1 disagreement found", self.compare(1))

    def test_a_reader_that_cannot_read_writes_nothing(self):
        before = self.area.state()
        self.assertIn("nothing was written", self.compare(2, FAKE_FAIL_STEP="read"))
        self.assertEqual(self.area.state(), before)

    def test_a_record_edited_by_hand_is_not_trusted(self):
        self.settled()
        record = json.loads(self.kept.read_text(encoding="utf-8"))
        record["verdicts"][0]["a"]["quote"] = "words nobody ever wrote"
        record["stated"]["docs/plan.md"][0]["quote"] = "other words nobody wrote"
        self.kept.write_text(json.dumps(record), encoding="utf-8")
        self.area.commit(self.area.main, "Edited")
        said = self.compare(1)
        self.assertNotIn("nobody", said)
        self.assertIn('"barn is red today"', said)
        self.kept.write_text('{"read": 3}', encoding="utf-8")
        self.area.commit(self.area.main, "Edited")
        self.assertIn("1 disagreement found", self.compare(1))

    def test_only_what_is_committed_is_read(self):
        self.write("docs/guide.md", "# Guide\n\nHere the barn is blue today.\n")
        said = self.compare(0)
        self.assertIn("only what is committed was read", said)

    def test_a_command_of_ones_own_is_never_passed_over_for_another(self):
        self.assertIn("MIKI_READER", self.compare(2, MIKI_READER=""))

    def test_an_ingest_after_it_goes_on_as_before(self):
        self.settled()
        done = self.area.miki("ingest", str(self.area.main))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertTrue(self.kept.is_file())


if __name__ == "__main__":
    unittest.main()
