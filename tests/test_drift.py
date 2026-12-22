"""Fast tests of miki drift, with a stand-in for the reader. No model is called. Run: make test"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from area import TESTS, Area

sys.path.insert(0, str(TESTS.parent))
import drift

FAKE = f"{sys.executable} {TESTS / 'fake_drift_reader.py'}"


def side(project: str, decision: str, standard: bool = False) -> dict:
    return {"project": project, "file": f"{decision}.md", "line": 1, "quote": decision, "decision": decision, "standard": standard, "question": "t"}


class Settle(unittest.TestCase):
    """The rule for who drifts, with no reader at all: two sides agree when their decision is the same word."""

    def settle(self, *sides: dict, excepted: tuple = (), **said: str) -> dict | None:
        verdicts = {drift.pair(a, b): {"answer": said.get(f"{a['project']}_{b['project']}", "same" if a["decision"] == b["decision"] else "different"), "why": "w"}
                    for n, a in enumerate(sides) for b in sides[n + 1 :] if a["project"] != b["project"]}  # fmt: skip
        return drift.settle("t", list(sides), verdicts, lambda project, file: project in excepted)

    def test_one_of_three_drifts_from_most(self):
        one = self.settle(side("a", "x"), side("b", "x"), side("c", "y"))
        self.assertEqual((one["by"], one["drift"]), ("most", ["c"]))

    def test_two_projects_make_no_norm(self):
        one = self.settle(side("a", "x"), side("b", "y"))
        self.assertEqual((one["by"], one["drift"], one["answers"]), (None, [], 2))

    def test_half_is_not_most(self):
        self.assertEqual(self.settle(side("a", "x"), side("b", "x"), side("c", "y"), side("d", "z"))["drift"], [])

    def test_a_standard_outweighs_most(self):
        one = self.settle(side("team", "y", True), side("a", "x"), side("b", "x"), side("c", "x"), side("d", "y"))
        self.assertEqual((one["by"], one["drift"]), ("standard", ["a", "b", "c"]))

    def test_a_standard_needs_only_one_project(self):
        self.assertEqual(self.settle(side("team", "y", True), side("a", "x"))["drift"], ["a"])

    def test_a_recorded_exception_is_not_drift(self):
        one = self.settle(side("team", "y", True), side("a", "x"), side("b", "x"), excepted=("a",))
        self.assertEqual((one["drift"], one["excused"]), (["b"], ["a"]))

    def test_a_project_with_two_answers_does_not_drift_when_one_is_the_norm(self):
        self.assertEqual(self.settle(side("a", "x"), side("b", "x"), side("c", "x"), side("c", "y"))["drift"], [])

    def test_an_unrelated_decision_is_not_counted(self):
        self.assertIsNone(self.settle(side("a", "x"), side("b", "y"), a_b="unrelated"))
        one = self.settle(side("a", "x"), side("b", "x"), side("c", "y"), a_c="unrelated", b_c="unrelated")
        self.assertEqual((one["by"], one["drift"]), (None, []))

    def test_answers_that_do_not_fit_together_name_nobody(self):
        one = self.settle(side("a", "x"), side("b", "x"), side("c", "x"), side("d", "y"), a_c="different")
        self.assertEqual((one["clear"], one["drift"]), (False, []))


    def test_what_every_project_chose_is_agreed_whatever_one_of_them_chose_besides(self):
        a, b, c = side("a", "x"), side("b", "x"), dict(side("b", "y"), quote="more")
        verdicts = {drift.pair(a, b): {"answer": "same", "why": ""}, drift.pair(a, c): {"answer": "different", "why": ""},
                    drift.pair(b, c): {"answer": "different", "why": ""}}  # fmt: skip
        found = drift.settle("t", [a, b, c], verdicts, lambda *two: False)
        self.assertEqual((found["answers"], found["drift"], len(found["sides"])), (1, [], 2))

    def test_verdicts_that_contradict_each_other_do_not_count_as_agreement(self):
        a, more, b, c = side("a", "x"), dict(side("a", "x"), quote="more"), side("b", "x"), dict(side("b", "y"), quote="besides")
        verdicts = {drift.pair(*two): {"answer": answer, "why": ""} for two, answer in (
            ((a, b), "same"), ((a, more), "same"), ((more, b), "different"), ((a, c), "different"), ((more, c), "different"))}  # fmt: skip
        found = drift.settle("t", [a, more, b, c], verdicts, lambda *two: False)
        self.assertEqual((found["clear"], found["answers"], found["drift"]), (False, 2, []))

    def test_replies_that_agree_on_two_projects_count_though_they_point_to_other_records(self):
        a, b, c = side("a", "x"), dict(side("a", "x"), quote="more"), side("b", "y")
        one, two = drift.pair(a, c), drift.pair(b, c)
        no, yes = {"answer": "unrelated", "why": ""}, {"answer": "different", "why": "so"}
        replies = [{one: yes, two: no}, {one: no, two: yes}, {one: no, two: no}]
        self.assertEqual(drift.agreed(replies, 3), {one: yes, two: yes})
        self.assertEqual(drift.agreed(replies[1:], 3), {})

    def test_answers_judged_unrelated_are_two_topics(self):
        a, b, c, d = (dict(side(*two), question="Colour") for two in (("a", "x"), ("b", "x"), ("c", "y"), ("d", "y")))
        verdicts = {drift.pair(a, b): {"answer": "same"}, drift.pair(c, d): {"answer": "same"}, drift.pair(a, c): {"answer": "unrelated"}}
        self.assertEqual(drift.related([a, b, c, d], verdicts), [("Colour", [a, b]), ("Colour", [c, d])])


class Practices(unittest.TestCase):
    def test_each_question_asks_one_thing(self):
        """Asked where secrets are kept and how they are handed over, one run answered the first and missed the second."""
        page = Path(drift.__file__).with_name("practices.md").read_text(encoding="utf-8")
        questions = [line[2:] for line in page.split("## Questions")[1].splitlines() if line.startswith("- ")]
        self.assertGreater(len(questions), 10)
        self.assertEqual([one for one in questions if ", " in one or ":" in one], [])


class Command(unittest.TestCase):
    def setUp(self) -> None:
        self.area = Area(f"{sys.executable} {TESTS / 'fake_agent.py'}")
        self.addCleanup(self.area.close)
        self.reads = self.area.root / "reads.txt"
        assert self.area.miki("init", str(self.area.main)).returncode == 0
        (self.area.main / "practices.md").write_text("# Practices\n\n## Questions\n\n- barn\n", encoding="utf-8")
        self.area.commit(self.area.main, "Ask about the barn")
        for name, colour in (("one", "red"), ("two", "red"), ("three", "blue")):
            self.decide(name, 1, f"The barn is {colour} today.")

    def decide(self, name: str, number: int, text: str, status: str = "accepted", folder: str = "docs/adr") -> None:
        project = self.area.root / name
        if not project.exists():
            project.mkdir()
            self.area.git(project, "init", "-q", "-b", "main")
            listed = json.loads((self.area.main / "miki.json").read_text(encoding="utf-8"))
            listed["projects"][name] = f"../{name}"
            (self.area.main / "miki.json").write_text(json.dumps(listed), encoding="utf-8")
            self.area.commit(self.area.main, f"List {name}")
        path = project / folder / f"{number:03d}-choice.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {number}. Choice\n\n## Status\n\n{status}\n\n## Decision\n\n{text}\n", encoding="utf-8")
        self.area.commit(project, "Decide")

    def drift(self, code: int, **env: str) -> str:
        self.reads.unlink(missing_ok=True)
        done = self.area.miki("drift", str(self.area.main), **{"MIKI_READER": FAKE, "MIKI_TEST_READS": str(self.reads), **env})
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout

    def steps(self) -> list[str]:
        return self.reads.read_text(encoding="utf-8").splitlines() if self.reads.is_file() else []

    def test_the_project_that_differs_is_named_and_a_second_run_asks_nothing(self):
        heads = {p.name: self.area.head(p) for p in self.area.projects()}
        said = self.drift(1, FAKE_INVENT="1")
        self.assertIn("barn: three differs from most projects\n", said)
        self.assertIn("three/docs/adr/001-choice.md:9: barn is blue today", said)
        self.assertIn("words are not in the record", said)
        self.assertEqual({p.name: self.area.head(p) for p in self.area.projects()}, heads)  # it never writes in a project
        self.assertEqual(self.area.git(self.area.main, "log", "-1", "--format=%s").strip(), "Compare what the projects decided")
        before = self.area.state()
        self.assertIn("nothing was asked", self.drift(1, FAKE_FAIL_STEP="read"))
        self.assertEqual((self.steps(), self.area.state()), ([], before))

        self.decide("three", 1, "The barn is red today.")  # settled in the project: only that record is read again
        self.assertIn("0 with drift", self.drift(0))
        self.assertEqual([line for line in self.steps() if line.startswith("read")], ["read three/docs/adr/001-choice.md"])

    def test_a_team_decision_rules_and_a_recorded_exception_answers_it(self):
        self.decide("team", 4, "The barn is blue today.")
        said = self.drift(1)
        self.assertIn("barn: one, two differ from the team's decision\n", said)
        self.decide("one", 2, "Exception to: team/ADR-004, as the paint was bought.")
        self.decide("two", 2, "Exception to: team/ADR-009, which is no decision.")
        self.assertIn("barn: two differs from the team's decision\n", self.drift(1))

    def test_what_no_longer_holds_is_not_compared(self):
        self.decide("three", 1, "The barn is blue today.", "superseded")
        self.assertIn("0 with drift", self.drift(0))
        self.decide("three", 1, "The barn is blue today.")
        self.decide("three", 2, "Nothing.\n\nSupersedes: ADR-001")
        self.assertIn("0 with drift", self.drift(0))

    def test_decisions_in_a_folder_of_another_name_count(self):
        self.area.git(self.area.root / "three", "mv", "docs/adr", "docs/decisions")
        self.area.commit(self.area.root / "three", "Rename")
        self.assertIn("three/docs/decisions/001-choice.md", self.drift(1))

    def test_a_run_that_lost_a_request_is_not_a_pass(self):
        self.assertIn("nothing was written", self.drift(2, FAKE_FAIL_STEP="read"))
        self.assertIn("did not finish", self.drift(1, FAKE_FAIL_STEP="judge"))
        self.assertIn("three differs", self.drift(1))

    def test_a_close_call_is_settled_by_most_verdicts(self):
        self.assertIn("0 with drift", self.drift(0, FAKE_VERDICTS="ssd"))

    def test_only_what_the_list_asks_is_compared_and_a_new_question_is_asked_of_every_record(self):
        self.decide("one", 2, "The gate is open today.")
        self.decide("two", 2, "The gate is shut today.")
        self.assertNotIn("gate", self.drift(1))
        page = self.area.main / "practices.md"
        page.write_text(page.read_text(encoding="utf-8") + "- gate\n", encoding="utf-8")
        self.area.commit(self.area.main, "Ask about the gate")
        said = self.drift(1)
        self.assertIn("Decided differently, with no team decision and no majority\n\ngate\n", said)
        page.write_text("# Practices\n", encoding="utf-8")
        self.assertIn("nothing to ask", self.drift(2))

    def test_a_wiki_with_no_list_uses_the_one_miki_comes_with(self):
        (self.area.main / "practices.md").unlink()
        self.area.commit(self.area.main, "No list")
        self.assertIn("0 with drift", self.drift(0))

    def test_verdicts_that_never_agree_are_not_a_pass(self):
        self.assertIn("no clear verdict", self.drift(1, FAKE_VERDICTS="sdu"))

    def test_one_project_has_nothing_to_be_compared_with(self):
        with tempfile.TemporaryDirectory() as hold:
            main = Path(hold) / "wiki"
            self.assertEqual(self.area.miki("init", str(main)).returncode, 0)
            self.assertEqual(self.area.miki("drift", str(main), MIKI_READER=FAKE).returncode, 2)


if __name__ == "__main__":
    unittest.main()
