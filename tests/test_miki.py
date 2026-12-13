"""Fast tests: miki with a stand-in agent, on two tiny projects. No model is called. Run: make test"""

import sys
import unittest

from area import TESTS, Area

FAKE = f"{sys.executable} {TESTS / 'fake_agent.py'}"


class MikiTest(unittest.TestCase):
    def setUp(self) -> None:
        self.area = Area(FAKE)
        self.main = self.area.main
        self.alpha = self.area.root / "alpha"

    def tearDown(self) -> None:
        self.area.close()

    def ingest(self, **env: str):
        done = self.area.miki("ingest", str(self.main), **env)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done


class SetUp(MikiTest):
    def test_init_and_add_twice_change_nothing(self):
        self.area.start()
        before = self.area.state()
        self.area.start()
        self.assertEqual(self.area.state(), before)

    def test_add_writes_one_block_and_keeps_the_rest(self):
        self.area.start()
        self.area.start()
        text = (self.alpha / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("Run the tests with `make test`.", text)
        self.assertEqual(text.count("<!-- miki:start -->"), 1)


class Sync(MikiTest):
    def test_copies_committed_docs_and_prose_only(self):
        self.area.start()
        (self.alpha / "docs" / "notes" / "draft.md").write_text("D-1: not committed yet.\n", encoding="utf-8")
        self.area.miki("sync", str(self.main))
        raw = self.main / "raw" / "alpha"
        copied = sorted(p.relative_to(raw).as_posix() for p in raw.rglob("*") if p.is_file())
        self.assertEqual(copied, ["CHANGELOG.md", "README.md", "docs/adr/0001-read-orders-through-a-view.md",
                                  "docs/notes/orders.md"])  # fmt: skip

    def test_sync_starts_no_agent(self):
        self.area.start()
        self.area.miki("sync", str(self.main))
        self.assertEqual(self.area.calls(), [])


class Ingest(MikiTest):
    def test_one_call_then_running_again_changes_nothing(self):
        self.area.start()
        self.ingest()
        self.assertEqual(len(self.area.calls()), 1)
        self.assertIn("F-1", self.area.wiki_text())
        before = self.area.state()
        done = self.ingest()
        self.assertIn("no agent was started", done.stdout)
        self.assertEqual(len(self.area.calls()), 1)
        self.assertEqual(self.area.state(), before)

    def test_a_changed_fact_is_sent_alone_and_replaced(self):
        self.area.start()
        self.ingest()
        note = self.alpha / "docs" / "notes" / "orders.md"
        note.write_text(note.read_text(encoding="utf-8").replace("F-1", "F-3"), encoding="utf-8")
        self.area.commit(self.alpha, "Change a fact")
        self.ingest()
        last = self.area.calls()[-1]
        self.assertTrue(last.endswith("Changed since the last ingest: raw/alpha/docs/notes/orders.md"), last)
        self.assertIn("F-3", self.area.wiki_text())
        self.assertNotIn("F-1", self.area.wiki_text())

    def test_a_failed_agent_commits_nothing(self):
        self.area.start()
        before = self.area.head(self.main)
        done = self.area.miki("ingest", str(self.main), MIKI_AGENT="false")
        self.assertEqual(done.returncode, 1)
        self.assertEqual(self.area.head(self.main), before)


class CheckAndLog(MikiTest):
    def test_left_out_is_logged_without_a_repair(self):
        self.area.start()
        self.ingest()
        self.assertEqual(len(self.area.calls()), 1)
        log = self.area.log()  # one line for the ingest, naming the files
        self.assertEqual(log, [{"date": log[0]["date"], "kind": "left out",
                                "files": ["raw/alpha/CHANGELOG.md", "raw/alpha/README.md"]}])  # fmt: skip

    def test_a_wrong_page_is_repaired_and_logged(self):
        self.area.start()
        self.ingest(FAKE_MISTAKE="1")
        calls = self.area.calls()
        self.assertEqual([c.split(".")[0] for c in calls], ["Ingest", "Repair"])
        self.assertIn("`Z-9`", calls[1])
        self.assertNotIn("Z-9", self.area.wiki_text())
        wrong = [line for line in self.area.log() if line["kind"] == "wrong"]
        self.assertEqual(len(wrong), 1)
        self.assertTrue(wrong[0]["fixed"])

    def test_check_finds_a_wrong_page_and_a_gone_source(self):
        self.area.start()
        self.ingest()
        done = self.area.miki("check", str(self.main))
        self.assertIn("agree", done.stdout)
        page = self.main / "wiki" / "alpha.md"
        page.write_text(page.read_text(encoding="utf-8") + "- `Q-7` is new. (raw/alpha/docs/notes/orders.md)\n"
                        "- F-5 was removed. (raw/alpha/docs/notes/gone.md)\n", encoding="utf-8")  # fmt: skip
        found = self.area.miki("check", str(self.main)).stdout
        self.assertIn("states `Q-7`, which its source raw/alpha/docs/notes/orders.md does not", found)
        self.assertIn("cites raw/alpha/docs/notes/gone.md, which is gone", found)
        self.assertEqual(len(self.area.calls()), 1)

    def test_placeholders_line_breaks_and_spaces_in_names_are_read_as_written(self):
        self.area.start()
        notes = self.alpha / "docs" / "notes"
        (notes / "deploy.md").write_text("Scaffold `src/<pkg>/session.py`, then\nrun `ds deploy\n  all`.\n", encoding="utf-8")
        (notes / "old screens.md").write_text("S-1 is the screen set.\n", encoding="utf-8")
        self.area.commit(self.alpha, "Add deploy notes")
        self.area.miki("sync", str(self.main))
        (self.main / "wiki" / "deploy.md").write_text(
            "- `src/<pkg>/session.py` is scaffolded, and `ds deploy all` ships. (raw/alpha/docs/notes/deploy.md)\n"
            "- S-1 is the screen set. (raw/alpha/docs/notes/old screens.md)\n"
            "- The notes are in a folder. (raw/alpha/docs/notes/)\n"
            "- `src/<pkg>/other.py` is new. (raw/alpha/docs/notes/deploy.md)\n", encoding="utf-8")  # fmt: skip
        found = [f for f in self.area.miki("check", str(self.main)).stdout.splitlines() if f.startswith("wiki/deploy.md")]
        self.assertEqual(found, ["wiki/deploy.md states `src/<…>/other.py`, which its source raw/alpha/docs/notes/deploy.md does not"])

    def test_a_used_thing_with_no_page_is_found_and_repaired(self):
        self.area.start()
        for project, extra in ((self.alpha, "- Mailer, for receipts (only alpha uses it)\n"), (self.area.root / "beta", "")):
            (project / "docs" / "wiki.md").write_text(
                f"# {project.name}\n\nAn orders app.\n\n## Uses\n\n- **Billing** (v2) — reads its invoices\n{extra}", encoding="utf-8")
            self.area.commit(project, "Add the pointer")
        self.ingest()
        self.assertIn("agree", self.area.miki("check", str(self.main)).stdout)
        page = self.main / "wiki" / "alpha.md"
        page.write_text(page.read_text(encoding="utf-8").replace("Billing", "It").replace("Mailer", "It"), encoding="utf-8")
        found = self.area.miki("check", str(self.main)).stdout
        self.assertIn("raw/alpha/docs/wiki.md uses Billing, which no topic page citing raw/alpha/ covers", found)
        self.assertNotIn("Mailer", found)  # one project uses it: it needs no page of its own
        self.ingest()  # nothing changed in alpha, so the only call is the repair
        self.assertEqual(self.area.calls()[-1].split(".")[0], "Repair")
        self.assertIn("Billing", self.area.wiki_text())
        self.assertTrue([line for line in self.area.log() if " uses " in line.get("finding", "")][0]["fixed"])

    def test_a_note_no_page_cites_is_found_and_repaired(self):
        self.area.start()
        self.ingest()
        note = "raw/alpha/docs/notes/orders.md"
        page = self.main / "wiki" / "alpha.md"
        page.write_text("".join(line for line in page.read_text(encoding="utf-8").splitlines(True) if note not in line), encoding="utf-8")
        self.assertIn(f"{note} is a note, which no wiki page cites", self.area.miki("check", str(self.main)).stdout)
        self.ingest()  # nothing changed in alpha, so the only call is the repair
        self.assertEqual(self.area.calls()[-1].split(".")[0], "Repair")
        self.assertIn(note, self.area.wiki_text())
        self.assertTrue([line for line in self.area.log() if " is a note, " in line.get("finding", "")][0]["fixed"])

    def test_a_used_name_matches_without_the_or_api(self):
        self.area.start()
        for project in (self.alpha, self.area.root / "beta"):
            (project / "docs" / "wiki.md").write_text("# p\n\nAn app.\n\n## Uses\n\n- the OpenAI API — summaries\n", encoding="utf-8")
            self.area.commit(project, "Add the pointer")
        self.area.miki("sync", str(self.main))
        (self.main / "wiki" / "openai-api.md").write_text(
            "# OpenAI API\n\n- alpha summarises with it (raw/alpha/docs/wiki.md)\n- beta too (raw/beta/docs/wiki.md)\n", encoding="utf-8")
        found = self.area.miki("check", str(self.main)).stdout
        self.assertNotIn("uses the OpenAI API", found)


class Decisions(MikiTest):
    OLD = "raw/alpha/docs/adr/0001-read-orders-through-a-view.md"

    def adr(self, name: str, text: str, project=None) -> None:
        folder = (project or self.alpha) / "docs" / "adr"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")

    def replace_the_first(self, mark_old: bool) -> None:
        self.adr("0002-read-orders-from-the-table.md", "# 2. Read orders from the table\n\n## Status\n\naccepted\n\n"
                 "Supersedes: ADR-0001\n\nA-2: read `orders` directly.\n")  # fmt: skip
        if mark_old:
            old = self.alpha / "docs" / "adr" / "0001-read-orders-through-a-view.md"
            old.write_text(old.read_text(encoding="utf-8").replace("accepted", "superseded"), encoding="utf-8")
        self.area.commit(self.alpha, "Replace a decision")

    def test_the_decisions_page_shows_what_replaced_a_decision(self):
        self.area.start()
        self.replace_the_first(mark_old=True)
        self.ingest()
        page = (self.main / "wiki" / "decisions.md").read_text(encoding="utf-8")
        self.assertIn(f"| alpha/ADR-001 | 1. Read orders through a view | superseded | alpha/ADR-002 | {self.OLD} |", page)
        self.assertIn("| alpha/ADR-002 | 2. Read orders from the table | accepted |  |", page)
        found = self.area.miki("check", str(self.main)).stdout
        self.assertIn(f"wiki/alpha.md cites {self.OLD}, which alpha/ADR-002 replaced, without citing "
                      "raw/alpha/docs/adr/0002-read-orders-from-the-table.md", found)  # fmt: skip
        self.assertNotIn("but its status is", found)

    def test_a_replaced_decision_still_accepted_is_left_to_its_project(self):
        self.area.start()
        self.replace_the_first(mark_old=False)
        self.ingest()
        finding = f"{self.OLD} is replaced by alpha/ADR-002, but its status is accepted"
        self.assertIn(finding, self.area.miki("check", str(self.main)).stdout)
        self.assertFalse([c for c in self.area.calls() if finding in c])  # the wiki cannot fix a project's file
        self.assertIn({"date": self.area.log()[-1]["date"], "finding": finding, "kind": "project"}, self.area.log())
        calls = len(self.area.calls())
        self.ingest()  # settled: not asked again
        self.assertEqual(len(self.area.calls()), calls)

    def test_each_broken_declaration_is_one_finding(self):
        self.area.start()
        self.adr("0001-again.md", "# Again\n\n## Status\n\naccepted\n")
        self.adr("0002-no-status.md", "# No status\n\nStatus: decided\n")
        self.adr("0003-replaces-nothing.md", "# Replaces nothing\n\n## Status\n\naccepted\n\nSupersedes: ADR-9\n")
        self.adr("0004-a.md", "# A\n\n## Status\n\nsuperseded\n\nSupersedes: ADR-5\n")
        self.adr("0005-b.md", "# B\n\n## Status\n\nsuperseded\n\nSupersedes: ADR-4\n")
        self.area.commit(self.alpha, "Break some decisions")
        self.area.miki("sync", str(self.main))
        found = self.area.miki("check", str(self.main)).stdout.splitlines()
        adr = "raw/alpha/docs/adr/"
        for line, times in ((f"{adr}0001-again.md and {self.OLD} all have the number alpha/ADR-001", 1),
                            (f"{adr}0002-no-status.md has no status miki can read", 1),
                            (f"{adr}0003-replaces-nothing.md supersedes alpha/ADR-009, which no ADR is", 1),
                            ("which leads back to it", 2)):  # fmt: skip
            self.assertEqual(sum(line in f for f in found), times, (line, found))

    def test_a_team_decision_rules_out_what_a_project_uses(self):
        team = self.area.root / "team"
        self.adr("001-use-uv.md", "# 1. Use uv\n\n## Status\n\naccepted\n\nNot: pixi, conda\n", project=team)
        self.area.git(team, "init", "-q", "-b", "main")
        self.area.commit(team, "Start")
        (self.alpha / "docs" / "wiki.md").write_text("# alpha\n\nAn orders app.\n\n## Uses\n\n- pixi — environments\n", encoding="utf-8")
        self.area.commit(self.alpha, "Add the pointer")
        self.area.start()
        self.area.miki("sync", str(self.main))
        found = self.area.miki("check", str(self.main)).stdout
        self.assertIn("raw/alpha/docs/wiki.md uses pixi, which team/ADR-001 rules out", found)
        self.assertNotIn("conda, which", found)  # alpha does not use it


if __name__ == "__main__":
    unittest.main()
