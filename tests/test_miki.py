"""Fast tests: miki with a stand-in agent, on two tiny projects. No model is called. Run: make test"""

import json
import shutil
import re
import os
import subprocess
import sys
import unittest
from pathlib import Path

from area import TESTS, Area

FAKE = f"{sys.executable} {TESTS / 'fake_agent.py'}"


class MikiTest(unittest.TestCase):
    def setUp(self) -> None:
        self.area = Area(FAKE)
        self.main = self.area.main
        self.alpha = self.area.root / "alpha"

    def tearDown(self) -> None:
        self.area.close()

    def ingest(self, code: int = 0, **env: str):
        done = self.area.miki("ingest", str(self.main), **env)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done


class SetUp(MikiTest):
    def test_init_and_add_twice_change_nothing(self):
        self.area.start()
        before = self.area.state()
        self.area.start()
        self.assertEqual(self.area.state(), before)

    def test_init_starts_the_list_of_everyday_tools_and_keeps_the_teams_own(self):
        self.area.start()
        tools = self.area.main / "tools.md"
        self.assertIn("\n## Tools\n\n- git\n", tools.read_text(encoding="utf-8"))
        tools.write_text("# Everyday tools\n\n## Tools\n\n- git\n- just\n", encoding="utf-8")
        self.area.start()
        self.assertTrue(tools.read_text(encoding="utf-8").endswith("- just\n"))

    def test_add_writes_one_block_and_keeps_the_rest(self):
        self.area.start()
        self.area.start()
        text = (self.alpha / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("Run the tests with `make test`.", text)
        self.assertEqual(text.count("<!-- miki:start -->"), 1)
        rules = (TESTS.parent / "project.md").read_text(encoding="utf-8").replace("{{wiki}}", "../wiki/wiki/index.md")
        self.assertIn(f"<!-- miki:start -->\n{rules}<!-- miki:end -->\n", text)  # the block is the kit's project.md


class Install(MikiTest):
    def test_the_command_the_skill_and_the_wiki_are_set_up_once(self):
        home = self.area.root / "home"
        (home / ".claude" / "skills").mkdir(parents=True)
        self.assertEqual(self.area.miki("install", str(self.main), HOME=str(home)).returncode, 2)  # not a wiki yet
        self.area.start()
        done = self.area.miki("install", str(self.main), HOME=str(home))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertTrue((home / ".claude" / "skills" / "miki" / "SKILL.md").read_text(encoding="utf-8").startswith("---\nname: miki\n"))
        self.assertEqual((home / ".miki").read_text(encoding="utf-8"), f"{self.main.resolve()}\n")
        ran = subprocess.run([str(home / ".local" / "bin" / "miki")], capture_output=True, text=True)
        self.assertIn("miki new MAIN PROJECT TYPE", ran.stdout)
        self.assertEqual(self.area.miki("install", str(self.main), HOME=str(home)).stdout, "")  # again: nothing to do


class New(MikiTest):
    """One command makes a repo from a template in the wiki and connects it, with no agent."""

    def setUp(self) -> None:
        super().setUp()
        self.assertEqual(self.area.miki("init", str(self.main)).returncode, 0)
        for name, text in {
            "dot-gitignore": ".venv/\n",
            "pyproject.toml": '[project]\nname = "{{name}}"\ndescription = {{purpose_json}}\n',
            "src/__package__/__init__.py": '"""{{purpose}}"""\n',
            "tests/test_it.py": "from {{package}} import __doc__\n",
        }.items():
            (self.main / "templates" / "tool" / name).parent.mkdir(parents=True, exist_ok=True)
            (self.main / "templates" / "tool" / name).write_text(text, encoding="utf-8")
        self.made = self.area.root / "feed-model"

    def test_a_repo_is_made_from_the_template_and_connected(self):
        described = self.area.root / "described.txt"
        done = self.area.miki("new", str(self.main), str(self.made), "tool", 'Weekly "feed" use', "per barn", MIKI_TEST_DESCRIBED=str(described))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        files = set(self.area.git(self.made, "ls-files").split())
        self.assertEqual(files, {".gitignore", "AGENTS.md", "CLAUDE.md", "README.md", "docs/adr/000-template.md", "docs/log.md",
                                 "docs/status.md", "docs/wiki.md", "pyproject.toml", "src/feed_model/__init__.py", "tests/test_it.py"})  # fmt: skip
        self.assertEqual((self.made / "pyproject.toml").read_text(encoding="utf-8"),
                         '[project]\nname = "feed-model"\ndescription = "Weekly \\"feed\\" use per barn"\n')  # fmt: skip
        self.assertEqual((self.made / "tests" / "test_it.py").read_text(encoding="utf-8"), "from feed_model import __doc__\n")
        home = (self.made / "docs" / "wiki.md").read_text(encoding="utf-8")
        self.assertTrue(home.startswith('# feed-model\n\nWeekly "feed" use per barn\n\n## Uses\n'))
        self.assertIn("- [Status](status.md)", home)
        self.assertIn("<!-- miki:start -->", (self.made / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertEqual((self.made / "CLAUDE.md").read_text(encoding="utf-8"), "@AGENTS.md\n@docs/status.md\n")
        self.assertEqual(self.area.git(self.made, "status", "--porcelain"), "")
        self.assertFalse(described.exists())  # a new project says what it is itself: no agent is asked
        self.assertIn('"feed-model": "../feed-model"', (self.main / "miki.json").read_text(encoding="utf-8"))
        self.ingest()  # and the wiki reads it like any other project
        self.assertIn("## feed-model", (self.main / "wiki" / "status.md").read_text(encoding="utf-8"))

    def test_a_new_wiki_has_the_kits_five_types_and_keeps_the_teams_changes(self):
        kit = sorted(p.relative_to(TESTS.parent / "templates").as_posix() for p in (TESTS.parent / "templates").rglob("*") if p.is_file())
        self.assertEqual(self.area.git(self.main, "ls-files", "templates").split(), ["templates/" + f for f in kit])  # committed with the wiki
        self.assertNotIn("canon", "".join(p.read_text(encoding="utf-8") for p in (self.main / "templates").rglob("*") if p.is_file()))
        ours = self.main / "templates" / "python-cli" / "pyproject.toml"
        ours.write_text(ours.read_text(encoding="utf-8") + "# ours\n", encoding="utf-8")
        self.assertEqual(self.area.miki("init", str(self.main)).returncode, 0)
        self.assertTrue(ours.read_text(encoding="utf-8").endswith("# ours\n"))
        done = self.area.miki("new", str(self.main), str(self.made), "python-cli", "Feed use per barn")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("src/feed_model/cli.py", self.area.git(self.made, "ls-files").split())
        self.assertIn('feed-model = "feed_model.cli:app"', (self.made / "pyproject.toml").read_text(encoding="utf-8"))
        home = (self.made / "docs" / "wiki.md").read_text(encoding="utf-8")
        self.assertTrue(home.startswith("# feed-model\n\nFeed use per barn\n\n## Uses\n\n- GitLab — "), home)  # the scaffold says what it brings
        self.assertIn("## Pages", home)

    def test_plain_needs_no_template(self):
        done = self.area.miki("new", str(self.main), str(self.made), "plain", "Notes on feed")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(set(self.area.git(self.made, "ls-files").split()),
                         {"AGENTS.md", "CLAUDE.md", "README.md", "docs/adr/000-template.md", "docs/log.md", "docs/status.md",
                          "docs/wiki.md"})  # fmt: skip
        self.assertEqual((self.made / "README.md").read_text(encoding="utf-8"), "# feed-model\n\nNotes on feed\n")
        template = (self.made / "docs" / "adr" / "000-template.md").read_text(encoding="utf-8")
        self.assertEqual(template, (TESTS.parent / "adr-template.md").read_text(encoding="utf-8"))  # how a decision is written
        self.assertIn("- [NNN. A short name for the decision](adr/000-template.md)\n", (self.made / "docs" / "wiki.md").read_text(encoding="utf-8"))

    def test_a_template_the_project_has_is_left_alone(self):
        self.area.miki("new", str(self.main), str(self.made), "plain")
        self.area.git(self.made, "mv", "docs/adr/000-template.md", "docs/adr/TEMPLATE.md")
        (self.made / "docs" / "adr" / "TEMPLATE.md").write_text("# Ours\n", encoding="utf-8")
        self.area.git(self.made, "commit", "-qam", "Our own template")
        self.assertEqual(self.area.miki("add", str(self.main), str(self.made)).returncode, 0)
        self.assertEqual(sorted(p.name for p in (self.made / "docs" / "adr").iterdir()), ["TEMPLATE.md"])
        self.assertEqual((self.made / "docs" / "adr" / "TEMPLATE.md").read_text(encoding="utf-8"), "# Ours\n")

    def test_an_unknown_type_or_a_folder_that_is_there_changes_nothing(self):
        done = self.area.miki("new", str(self.main), str(self.made), "website")
        self.assertEqual(done.returncode, 2)
        self.assertIn("The types are: plain, analysis, ml-pipeline, python-cli, python-package, streamlit-app, tool.", done.stdout)
        self.assertFalse(self.made.exists())
        before = self.area.head(self.alpha)
        done = self.area.miki("new", str(self.main), str(self.alpha), "tool")
        self.assertEqual(done.returncode, 2)
        self.assertIn("is there already", done.stdout)
        self.assertEqual((self.area.head(self.alpha), self.area.git(self.alpha, "status", "--porcelain")), (before, ""))


class Add(MikiTest):
    """One command leaves a project fully connected: its agent reads the block, and its home page says
    what the project is and uses."""

    def add(self, project, **env: str):
        done = self.area.miki("add", str(self.main), str(project), **env)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done

    def test_claude_code_is_led_to_the_block_and_its_own_notes_stay(self):
        (self.alpha / "CLAUDE.md").write_text("# CLAUDE.md\n\nOwn notes.\n", encoding="utf-8")
        self.area.commit(self.alpha, "Own notes")
        self.area.start()
        self.assertEqual((self.alpha / "CLAUDE.md").read_text(encoding="utf-8"), "# CLAUDE.md\n\nOwn notes.\n\n@AGENTS.md\n@docs/status.md\n")
        self.assertEqual((self.area.root / "beta" / "CLAUDE.md").read_text(encoding="utf-8"), "@AGENTS.md\n@docs/status.md\n")
        before = self.area.state()
        self.area.start()
        self.assertEqual(self.area.state(), before)
        self.assertEqual(self.area.git(self.alpha, "status", "--porcelain"), "")

    def test_the_projects_agent_says_once_what_it_is_and_uses(self):
        asked = self.area.root / "described.txt"
        self.assertEqual(self.area.miki("init", str(self.main)).returncode, 0)
        self.add(self.alpha, MIKI_TEST_DESCRIBED=str(asked))
        home = self.area.git(self.alpha, "show", "HEAD:docs/wiki.md")
        self.assertIn("A stand-in project.\n\n## Uses\n\n<!-- miki:pages:start -->", home)
        self.assertEqual(self.area.git(self.alpha, "status", "--porcelain"), "")
        self.add(self.alpha, MIKI_TEST_DESCRIBED=str(asked))  # again: it has `## Uses`, so it is not asked
        self.assertEqual(asked.read_text(encoding="utf-8"), "alpha\n")

    def test_a_home_page_that_says_what_it_uses_is_not_asked_about(self):
        asked = self.area.root / "described.txt"
        (self.alpha / "docs" / "wiki.md").write_text("# alpha\n\nReads orders.\n\n## Uses\n\n- Snowflake \u2014 reads orders\n", encoding="utf-8")
        self.area.commit(self.alpha, "Say what it uses")
        self.assertEqual(self.area.miki("init", str(self.main)).returncode, 0)
        self.add(self.alpha, MIKI_TEST_DESCRIBED=str(asked))
        self.assertFalse(asked.exists())
        self.assertIn("- Snowflake \u2014 reads orders\n\n<!-- miki:pages:start -->", (self.alpha / "docs" / "wiki.md").read_text(encoding="utf-8"))

    def test_when_the_kits_rules_change_the_next_ingest_reads_everything_again(self):
        self.area.start()
        self.ingest()
        calls = len(self.area.calls())
        (self.main / "AGENTS.md").write_text("# Wiki\n\nThe rules as they were.\n", encoding="utf-8")
        self.area.commit(self.main, "An older kit wrote these rules")
        self.ingest()
        new = self.area.calls()[calls:]
        self.assertEqual(len(new), 1)
        self.assertIn("Its rules changed, so bring every page in line with them.", new[0])
        self.assertIn("raw/alpha/docs/notes/orders.md", new[0])
        self.assertIn("raw/beta/", new[0])
        self.assertIn("Do not retell the project's docs", (self.main / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertEqual(self.area.git(self.main, "status", "--porcelain"), "")
        self.ingest()  # again: nothing changes
        self.assertEqual(len(self.area.calls()), calls + 1)


class Status(MikiTest):
    """What is open right now: one page in each project, read at the start of every session, and one
    page in the wiki for all of them."""

    def open_page(self) -> str:
        return (self.main / "wiki" / "status.md").read_text(encoding="utf-8")

    def leave_open(self, text: str) -> None:
        with (self.alpha / "docs" / "status.md").open("a", encoding="utf-8") as page:
            page.write(text)
        self.area.commit(self.alpha, "Leave something open")

    def test_add_starts_the_page_and_every_session_reads_it(self):
        (self.alpha / "CLAUDE.md").write_text("Own notes.\n\n@AGENTS.md\n", encoding="utf-8")  # connected before there was a status page
        self.area.commit(self.alpha, "Own notes")
        self.area.start()
        self.assertTrue((self.alpha / "docs" / "status.md").read_text(encoding="utf-8").startswith("# Status\n"))
        self.assertEqual((self.alpha / "CLAUDE.md").read_text(encoding="utf-8"), "Own notes.\n\n@AGENTS.md\n@docs/status.md\n")
        self.assertIn("`docs/status.md` holds what is open right now", (self.alpha / "AGENTS.md").read_text(encoding="utf-8"))
        home = (self.alpha / "docs" / "wiki.md").read_text(encoding="utf-8")
        self.assertIn("Do not edit this list.\n\n- [Status](status.md)\n", home)  # first on the home page
        self.assertEqual(self.area.git(self.alpha, "status", "--porcelain"), "")

    def test_a_page_the_project_already_keeps_is_left_as_it_is(self):
        (self.alpha / "docs" / "status.md").write_text("# Status\n\n## Next\n\n- Ship N-7.\n", encoding="utf-8")
        self.area.commit(self.alpha, "Our own status")
        self.area.start()
        self.assertEqual((self.alpha / "docs" / "status.md").read_text(encoding="utf-8"), "# Status\n\n## Next\n\n- Ship N-7.\n")

    def test_what_is_open_reaches_the_wiki_with_no_agent(self):
        self.area.start()
        self.ingest()
        calls = len(self.area.calls())
        self.assertIn("## alpha\n\n[docs/status.md](../raw/alpha/docs/status.md), last changed ", self.open_page())
        self.assertIn("Nothing is open.", self.open_page())
        self.leave_open("\n## Waiting on Dana\n\n- Which view holds Q-42? Asked 2026-12-13, see [the note](notes/orders.md) and https://example.invalid/q.\n")
        done = self.ingest()
        self.assertEqual(len(self.area.calls()), calls, done.stdout)  # a status page is copied, not read by an agent
        page = self.open_page()
        self.assertIn("### Waiting on Dana\n\n- Which view holds Q-42? Asked 2026-12-13, see [the note](../raw/alpha/docs/notes/orders.md) "
                      "and https://example.invalid/q.", page)  # fmt: skip
        self.assertNotIn("Q-42", "".join(p.read_text(encoding="utf-8") for p in (self.main / "wiki").glob("*.md") if p.name != "status.md"))
        self.assertIn("(status.md)", (self.main / "wiki" / "index.md").read_text(encoding="utf-8"))
        self.assertEqual(self.area.git(self.main, "status", "--porcelain"), "")
        self.assertEqual(self.area.miki("check", str(self.main)).stdout.strip(), "The wiki and its sources agree.")
        before = self.area.state()
        self.ingest()
        self.assertEqual(self.area.state(), before)

    def test_a_line_about_what_the_docs_dropped_is_not_shown(self):
        notes = self.alpha / "docs" / "notes"
        notes.mkdir(exist_ok=True)
        (notes / "quirk.md").write_text("# Finding F-77\n\n`col_9` is zero before 2026-06-01.\n", encoding="utf-8")
        self.area.commit(self.alpha, "A finding")
        self.area.start()
        self.ingest()
        self.leave_open("\n## Waiting on Dana\n\n- Is F-77 right, or the wiki? Asked 2026-12-13.\n"
                        "\n## Next\n\n- Check Q-42, asked 2026-12-13.\n")
        self.ingest()
        self.assertIn("- Is F-77 right, or the wiki? Asked 2026-12-13.", self.open_page())  # the docs still state F-77
        self.area.git(self.alpha, "rm", "-q", "docs/notes/quirk.md")
        self.area.commit(self.alpha, "Drop the finding")
        calls = len(self.area.calls())
        self.ingest()
        page = self.open_page()
        self.assertNotIn("F-77", page)
        self.assertNotIn("Waiting on Dana", page)  # a heading with nothing left under it goes too
        self.assertIn("### Next\n\n- Check Q-42, asked 2026-12-13.\n\n1 line is not shown: it names something no project's docs "
                      "state any more, so it may be out of date. The project's own page still has it", page)  # fmt: skip
        self.assertIn("Is F-77 right", (self.main / "raw" / "alpha" / "docs" / "status.md").read_text(encoding="utf-8"))
        self.assertEqual(self.area.git(self.main, "status", "--porcelain"), "")
        before = self.area.state()
        self.ingest()  # again: the line stays out, and nothing changes
        self.assertEqual(self.area.state(), before)
        self.assertLessEqual(len(self.area.calls()) - calls, 2)  # the dropped note is ingested; the status page costs no call

    def test_work_that_came_after_the_page_shows(self):
        self.area.start()
        self.ingest()
        self.assertNotIn("came after it", self.open_page())
        (self.alpha / "job.py").write_text("print(1)\n", encoding="utf-8")
        self.area.commit(self.alpha, "Work, with the status page left alone")
        calls = len(self.area.calls())
        self.ingest()
        self.assertIn("1 commit outside `docs/` came after it.", self.open_page())
        self.assertEqual(len(self.area.calls()), calls)
        self.assertEqual(self.area.git(self.main, "status", "--porcelain"), "")


class Sync(MikiTest):
    def test_copies_committed_docs_and_prose_only(self):
        self.area.start()
        (self.alpha / "docs" / "notes" / "draft.md").write_text("D-1: not committed yet.\n", encoding="utf-8")
        self.area.miki("sync", str(self.main))
        raw = self.main / "raw" / "alpha"
        copied = sorted(p.relative_to(raw).as_posix() for p in raw.rglob("*") if p.is_file())
        self.assertEqual(copied, ["CHANGELOG.md", "README.md", "docs/adr/000-template.md", "docs/adr/0001-read-orders-through-a-view.md",
                                  "docs/log.md", "docs/notes/orders.md", "docs/status.md", "docs/wiki.md"])  # fmt: skip
        home = (raw / "docs" / "wiki.md").read_text(encoding="utf-8")  # the home page miki keeps in the project
        self.assertIn("### notes\n\n- [", home)
        self.assertIn("](notes/orders.md)", home)
        self.assertNotIn("draft.md", home)  # not committed, so not listed
        self.assertEqual(self.area.git(self.alpha, "status", "--porcelain").strip(), "?? docs/notes/draft.md")

    def test_a_project_on_a_branch_that_is_not_connected_is_left_alone(self):
        first = self.area.git(self.alpha, "rev-list", "--max-parents=0", "HEAD").strip()
        self.area.start()
        self.ingest()
        self.area.git(self.alpha, "switch", "-q", "-c", "production", first)  # miki add was run on another branch
        before = self.area.head(self.alpha)
        done = self.ingest()
        self.assertIn("alpha: production has no docs/wiki.md, so nothing was read or written there.", done.stdout)
        self.assertEqual(self.area.head(self.alpha), before)
        self.assertEqual(self.area.git(self.alpha, "status", "--porcelain"), "")
        self.assertTrue((self.main / "raw" / "alpha" / "docs" / "wiki.md").is_file())  # the wiki keeps what it read before
        self.assertIn("Its age is not known: the project is not on a branch that has it.", (self.main / "wiki" / "status.md").read_text(encoding="utf-8"))
        self.assertEqual(self.area.git(self.main, "status", "--porcelain"), "")

    def test_a_project_that_takes_changes_by_pull_request_gets_no_commit_on_a_branch_its_remote_has(self):
        self.area.git(self.area.root, "init", "-q", "--bare", "remote.git")
        self.area.git(self.alpha, "remote", "add", "origin", str(self.area.root / "remote.git"))
        self.area.git(self.alpha, "push", "-q", "-u", "origin", "main")
        start = self.area.head(self.alpha)
        self.assertEqual(self.area.miki("init", str(self.main)).returncode, 0)
        done = self.area.miki("add", str(self.main), str(self.alpha), "--by-pull-request")
        self.assertIn("alpha takes changes by pull request, and its remote has the branch it is on, main. Nothing was written there.", done.stdout)
        self.assertEqual((self.area.head(self.alpha), self.area.git(self.alpha, "status", "--porcelain")), (start, ""))
        self.area.git(self.alpha, "switch", "-q", "-c", "connect")  # on a new branch, miki add commits as it always does
        self.assertEqual(self.area.miki("add", str(self.main), str(self.alpha)).returncode, 0)
        self.assertTrue((self.alpha / "docs" / "status.md").is_file())
        self.assertEqual(self.area.git(self.alpha, "status", "--porcelain"), "")
        self.area.git(self.alpha, "switch", "-q", "main")  # the pull request is merged, then a doc is added
        self.area.git(self.alpha, "merge", "-q", "connect")
        self.area.git(self.alpha, "push", "-q")
        (self.alpha / "docs" / "notes" / "barns.md").write_text("# Barns\n\nB-3 holds 1200 head.\n", encoding="utf-8")
        self.area.commit(self.alpha, "A new note")
        before = self.area.head(self.alpha)
        done = self.ingest()
        self.assertIn("alpha: docs/wiki.md has a new list of pages. It is written and not committed", done.stdout)
        self.assertEqual(self.area.head(self.alpha), before)
        self.assertEqual(self.area.git(self.alpha, "status", "--porcelain").strip(), "M docs/wiki.md")
        self.assertIn("](notes/barns.md)", (self.alpha / "docs" / "wiki.md").read_text(encoding="utf-8"))
        self.assertIn("B-3", self.area.wiki_text())  # the wiki still reads what the project committed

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

    def test_a_wiki_with_a_remote_is_pushed_after_each_ingest(self):
        self.area.start()
        self.area.git(self.area.root, "init", "-q", "--bare", "wiki-remote.git")
        self.area.git(self.main, "remote", "add", "origin", str(self.area.root / "wiki-remote.git"))
        self.area.git(self.main, "push", "-q", "-u", "origin", "main")
        there = lambda: self.area.git(self.area.root / "wiki-remote.git", "rev-parse", "main").strip()
        self.assertIn("wiki: pushed to its remote.", self.ingest().stdout)
        self.assertEqual(there(), self.area.head(self.main))
        self.assertNotIn("pushed", self.ingest().stdout)  # nothing new: nothing sent
        self.area.git(self.main, "remote", "set-url", "origin", str(self.area.root / "gone.git"))
        (self.alpha / "docs" / "notes" / "more.md").write_text("M-5 is one more fact.\n", encoding="utf-8")
        self.area.commit(self.alpha, "One more note")
        done = self.ingest()  # the remote cannot be reached: the ingest still finishes and keeps its commit
        self.assertIn("the push to its remote did not go through, so its commits wait here", done.stdout)
        self.assertEqual(self.area.git(self.main, "status", "--porcelain"), "")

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

    def machine(self, *agents: str) -> str:
        """A PATH that has only these agents: each a stand-in that writes down how it was started, then fails."""
        bin = self.area.root / "bin"
        bin.mkdir(exist_ok=True)
        for name in agents:
            (bin / name).write_text(f'#!/bin/sh\nprintf "%s\\n" {name} "$@" > "{self.area.root}/started.txt"\nexit 1\n', encoding="utf-8")
            (bin / name).chmod(0o755)
        rest = [d for d in os.environ["PATH"].split(os.pathsep) if d and not any((Path(d) / a).exists() for a in ("claude", "cortex"))]
        return os.pathsep.join([str(bin), *rest])

    def started(self) -> list:
        return (self.area.root / "started.txt").read_text(encoding="utf-8").splitlines()

    def test_with_no_agent_named_claude_code_is_started_and_held_to_files(self):
        self.area.start()
        self.area.miki("ingest", str(self.main), MIKI_AGENT="", PATH=self.machine("claude", "cortex"))
        started = self.started()
        self.assertEqual(started[:2] + started[3:], ["claude", "-p", "--permission-mode", "acceptEdits", "--allowedTools", "Read,Glob,Grep,Edit,Write"])
        self.assertTrue(started[2].startswith("Ingest. Follow AGENTS.md."), started[2])

    def test_where_only_cortex_code_is_installed_it_is_started_with_the_request_first(self):
        self.area.start()
        before = self.area.head(self.main)
        done = self.area.miki("ingest", str(self.main), MIKI_AGENT="", PATH=self.machine("cortex"))
        started = self.started()
        self.assertEqual(started[:2] + started[3:], ["cortex", "exec", "--allowed", "Read,Glob,Grep,Edit,Write"])  # --allowed takes every word after it
        self.assertTrue(started[2].startswith("Ingest. Follow AGENTS.md."), started[2])
        self.assertEqual((done.returncode, self.area.head(self.main)), (1, before))  # the stand-in fails, so nothing is committed

    def test_cortex_code_can_be_named_where_both_are_installed(self):
        self.area.start()
        self.area.miki("ingest", str(self.main), MIKI_AGENT="cortex", PATH=self.machine("claude", "cortex"))
        self.assertEqual(self.started()[:2], ["cortex", "exec"])

    def test_a_machine_with_no_agent_is_told_so(self):
        self.area.start()
        done = self.area.miki("ingest", str(self.main), MIKI_AGENT="", PATH=self.machine())
        self.assertEqual(done.returncode, 1)
        self.assertIn("There is no agent to start", done.stdout)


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
        self.area.commit(self.main, "A bad edit")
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
        self.area.commit(self.main, "A bad edit")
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


class Index(MikiTest):
    """A project's docs/ as a wiki, on a repo shaped like a real one: folders miki has no name for,
    a decision template, and status written inline."""

    def setUp(self) -> None:
        super().setUp()
        self.fleet = self.area.root / "fleet"
        for name, text in {
            "wiki.md": "# fleet\n\nRuns the compute servers.\n\n## Uses\n\n- GitLab \u2014 runs the jobs\n",
            "runners.md": "# Runners\n\nSee [the first handoff](handoffs/2026-11-15-from-the-old-tool.md) and `[not a link](gone.md)`.\n",
            "adr/000-template.md": "# ADR-NNN: Title\n\n**Status:** Proposed | Accepted\n",
            "adr/002-one-inventory.md": "# ADR-002: One inventory\n\n**Status:** Accepted **Date:** 2026-09-14\n\nGitLab runs the jobs.\n",
            "adr/008-merge the tools.md": "# ADR-008: Merge the tools\n\n**Status:** Draft / proposed; not accepted or deployed.\n",
            "handoffs/2026-11-15-from-the-old-tool.md": "# Handoff: from the old tool\n",
            "evaluations/run-1/results.csv": "id,passed\n1,yes\n",
            "reference/deploy.sh.ref": "#!/usr/bin/env bash\n",
            "log.md": "# Log\n",
            "status.md": "# Status\n",
        }.items():
            (self.fleet / "docs" / name).parent.mkdir(parents=True, exist_ok=True)
            (self.fleet / "docs" / name).write_text(text, encoding="utf-8")
        self.home = self.fleet / "docs" / "wiki.md"

    def test_every_file_in_docs_is_a_link_on_the_home_page(self):
        done = self.area.miki("index", str(self.fleet))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        home = self.home.read_text(encoding="utf-8")
        self.assertTrue(home.startswith("# fleet\n\nRuns the compute servers.\n\n## Uses\n\n- GitLab \u2014 runs the jobs\n\n<!-- miki:pages:start -->"))
        for line in ("- [Runners](runners.md)",
                     "### adr\n\n- [ADR-NNN: Title](adr/000-template.md)\n",  # a template has no status
                     "- [ADR-002: One inventory](adr/002-one-inventory.md) \u2014 accepted",
                     "- [ADR-008: Merge the tools](adr/008-merge%20the%20tools.md) \u2014 proposed",
                     "### evaluations/run-1\n\n- [results.csv](evaluations/run-1/results.csv)",
                     "### handoffs\n\n- [Handoff: from the old tool](handoffs/2026-11-15-from-the-old-tool.md)",
                     "### reference\n\n- [deploy.sh.ref](reference/deploy.sh.ref)"):
            self.assertIn(line, home)
        self.assertNotIn("(wiki.md)", home)
        self.assertEqual(self.area.miki("index", str(self.fleet)).returncode, 0)  # again: nothing changes
        self.assertEqual(self.home.read_text(encoding="utf-8"), home)

    def test_a_new_file_joins_the_list_and_what_the_agent_wrote_stays(self):
        self.area.miki("index", str(self.fleet))
        self.home.write_text(self.home.read_text(encoding="utf-8").replace("runs the jobs", "runs every job"), encoding="utf-8")
        (self.fleet / "docs" / "journal").mkdir()
        (self.fleet / "docs" / "journal" / "day-1.md").write_text("# Day 1\n", encoding="utf-8")
        self.area.miki("index", str(self.fleet))
        home = self.home.read_text(encoding="utf-8")
        self.assertIn("runs every job", home)
        self.assertIn("### journal\n\n- [Day 1](journal/day-1.md)", home)
        self.assertEqual(home.count("<!-- miki:pages:start -->"), 1)

    def test_a_link_that_names_what_its_page_dropped_gets_the_pages_title(self):
        notes = self.fleet / "docs" / "notes"
        notes.mkdir()
        (notes / "orders.md").write_text("# Finding F-901\n\n`col_1` is zero before 2026-06-01.\n", encoding="utf-8")
        self.home.write_text("# fleet\n\nRuns the jobs.\n\n## Key docs\n\n- [Finding F-001](notes/orders.md)\n"
                             "- [How `col_1` was checked](notes/orders.md)\n- [The runners](runners.md)\n", encoding="utf-8")
        done = self.area.miki("index", str(self.fleet))
        home = self.home.read_text(encoding="utf-8")
        self.assertIn("- [Finding F-901](notes/orders.md)\n- [How `col_1` was checked](notes/orders.md)\n- [The runners](runners.md)\n", home)
        self.assertNotIn("F-001", home)
        self.assertIn('fleet: docs/wiki.md called notes/orders.md "Finding F-001", which that page does not say.', done.stdout)
        before = home
        again = self.area.miki("index", str(self.fleet))  # again: nothing changes, nothing is said
        self.assertEqual(self.home.read_text(encoding="utf-8"), before)
        self.assertNotIn("called", again.stdout)

    def test_ingest_keeps_the_home_page_and_commits_it_alone(self):
        self.area.git(self.fleet, "init", "-q", "-b", "main")
        self.area.commit(self.fleet, "Start")
        self.area.start()
        self.assertIn("- [Runners](runners.md)", self.area.git(self.fleet, "show", "HEAD:docs/wiki.md"))
        (self.fleet / "docs" / "journal.md").write_text("# Journal\n", encoding="utf-8")
        (self.fleet / "staged.txt").write_text("someone's work in progress\n", encoding="utf-8")
        self.area.git(self.fleet, "add", "docs/journal.md", "staged.txt")
        self.area.git(self.fleet, "commit", "-q", "-m", "Add a journal", "--", "docs/journal.md")
        self.ingest()
        self.assertIn("- [Journal](journal.md)", self.area.git(self.fleet, "show", "HEAD:docs/wiki.md"))
        self.assertEqual(self.area.git(self.fleet, "show", "--name-only", "--format=", "HEAD").strip(), "docs/wiki.md")
        self.assertEqual(self.area.git(self.fleet, "status", "--porcelain").strip(), "A  staged.txt")  # left as it was
        before = self.area.state()
        self.ingest()  # again: nothing changes
        self.assertEqual(self.area.state(), before)

    def test_a_home_page_with_changes_of_its_own_is_not_committed(self):
        self.area.git(self.fleet, "init", "-q", "-b", "main")
        self.area.commit(self.fleet, "Start")
        self.area.start()
        head = self.area.head(self.fleet)
        self.home.write_text(self.home.read_text(encoding="utf-8").replace("runs the jobs", "runs every job"), encoding="utf-8")
        (self.fleet / "docs" / "journal.md").write_text("# Journal\n", encoding="utf-8")
        self.area.git(self.fleet, "add", "docs/journal.md")
        self.area.git(self.fleet, "commit", "-q", "-m", "Add a journal", "--", "docs/journal.md")
        done = self.area.miki("sync", str(self.main))
        self.assertIn("has changes of its own", done.stdout)
        self.assertIn("- [Journal](journal.md)", self.home.read_text(encoding="utf-8"))
        self.assertEqual(self.area.git(self.fleet, "log", "--format=%s", f"{head}..HEAD").strip(), "Add a journal")

    def test_the_index_leads_into_each_projects_docs_or_it_is_repaired(self):
        self.area.git(self.fleet, "init", "-q", "-b", "main")
        self.area.commit(self.fleet, "Start")
        self.area.start()
        self.ingest(FAKE_NO_DOCS_LINK="1")
        finding = "wiki/index.md has no link to raw/fleet/docs/wiki.md, the home page of fleet's docs"
        self.assertTrue([c for c in self.area.calls() if c.startswith("Repair.") and finding in c])
        self.assertIn("(../raw/fleet/docs/wiki.md)", (self.main / "wiki" / "index.md").read_text(encoding="utf-8"))
        self.assertTrue([c for c in self.area.calls() if c.startswith("Repair.") and "has no link to wiki/status.md" in c])
        self.assertIn("(status.md)", (self.main / "wiki" / "index.md").read_text(encoding="utf-8"))
        self.assertTrue((self.main / "raw" / "fleet" / "docs" / "handoffs" / "2026-11-15-from-the-old-tool.md").is_file())
        self.assertNotIn("has no link to", self.area.miki("check", str(self.main)).stdout)

    def test_what_is_out_of_place_is_printed_until_it_is_moved(self):
        (self.fleet / "docs" / "decisions").mkdir()
        (self.fleet / "docs" / "decisions" / "2026-10-21-one-queue.md").write_text("# One queue\n", encoding="utf-8")
        (self.fleet / "docs" / "adr" / "009-no-word.md").write_text("# ADR-009: No word\n", encoding="utf-8")
        (self.fleet / "docs" / "log.md").unlink()
        done = self.area.miki("index", str(self.fleet))
        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stdout.splitlines(), [
            "docs/adr/009-no-word.md has no status miki can read: `## Status`, then proposed, accepted, superseded or rejected",
            "docs/decisions/2026-10-21-one-queue.md is a decision outside docs/adr/",
            "docs/log.md is missing: miki add starts it"])  # fmt: skip
        (self.fleet / "docs" / "decisions" / "2026-10-21-one-queue.md").rename(self.fleet / "docs" / "adr" / "010-one-queue.md")
        for name in ("009-no-word.md", "010-one-queue.md"):
            with (self.fleet / "docs" / "adr" / name).open("a", encoding="utf-8") as page:
                page.write("\n## Status\n\naccepted\n")
        (self.fleet / "docs" / "log.md").write_text("# Log\n", encoding="utf-8")
        done = self.area.miki("index", str(self.fleet))
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("nothing is out of place", done.stdout)

    def test_a_file_git_ignores_is_not_listed(self):
        self.area.git(self.fleet, "init", "-q", "-b", "main")
        (self.fleet / ".gitignore").write_text("docs/drafts/\n", encoding="utf-8")
        (self.fleet / "docs" / "drafts").mkdir()
        (self.fleet / "docs" / "drafts" / "reply.md").write_text("# A private draft\n", encoding="utf-8")
        (self.fleet / "docs" / "fresh.md").write_text("# Not committed yet\n", encoding="utf-8")
        self.assertEqual(self.area.miki("index", str(self.fleet)).returncode, 0)
        home = self.home.read_text(encoding="utf-8")
        self.assertNotIn("drafts", home)
        self.assertIn("- [Not committed yet](fresh.md)", home)

    def test_a_link_that_leads_nowhere_is_printed(self):
        (self.fleet / "docs" / "runners.md").write_text("# Runners\n\nSee [the plan](plans/gone.md#part-2) and [the site](https://example.com).\n", encoding="utf-8")
        done = self.area.miki("index", str(self.fleet))
        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stdout.strip(), "docs/runners.md links to plans/gone.md#part-2, which is not there")

    def test_the_wiki_reads_a_status_written_inline_and_skips_the_template(self):
        self.area.git(self.fleet, "init", "-q", "-b", "main")
        self.area.commit(self.fleet, "Start")
        self.area.start()
        self.ingest()
        page = (self.main / "wiki" / "decisions.md").read_text(encoding="utf-8")
        self.assertIn("| fleet/ADR-002 | ADR-002: One inventory | accepted |", page)
        self.assertIn("| fleet/ADR-008 | ADR-008: Merge the tools | proposed |", page)
        self.assertNotIn("ADR-000", page)
        self.assertNotIn("has no status miki can read", self.area.miki("check", str(self.main)).stdout)


class OfOthers(MikiTest):
    """What a project says it uses of another project is looked for in that project."""

    def test_a_command_the_other_project_no_longer_has_is_printed(self):
        self.area.start()
        beta, home = self.area.root / "beta", self.area.root / "home"
        home.mkdir()
        (home / ".miki").write_text(f"{self.main}\n", encoding="utf-8")
        (beta / "run.sh").write_text("# beta load: fills the orders\n", encoding="utf-8")
        self.area.commit(beta, "A command")
        page = self.alpha / "docs" / "wiki.md"
        text = page.read_text(encoding="utf-8")

        (self.alpha / "docs" / "adr" / "0002-fill-orders-with-beta.md").write_text("# 2. Fill the orders with beta\n\n## Status\n\naccepted\n\nbeta fills the orders that Snowflake holds.\n", encoding="utf-8")

        def index(line: str):
            page.write_text(text.replace("## Uses\n", "## Uses\n\n" + line + "\n", 1), encoding="utf-8")
            return self.area.miki("index", str(self.alpha), HOME=str(home))

        self.assertIn("## Uses\n", text)
        done = index("- beta (`beta load`, `beta drop`) — fills the orders, read by `app.py`")
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(done.stdout.splitlines(), ["docs/wiki.md uses `beta drop` of beta, which is not in beta's committed files"])
        for line in ("- beta (`beta load`) — fills the orders, read by `gone.py`",  # code font after the brackets is the project's own
                     "- beta — fills the orders with `beta drop`",  # nothing in brackets after the name
                     "- beta — `beta drop` is gone (and so is this)",  # brackets, but not right after the name
                     "- Snowflake (`beta drop`) — not a project in the wiki"):
            done = index(line)
            self.assertEqual(done.returncode, 0, line + "\n" + done.stdout + done.stderr)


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
        done = self.ingest(1)  # the page still cites only the old decision: the wiki is committed and not published
        self.assertIn("1 page(s) are still wrong, so the wiki is not published: wiki/alpha.md cites", done.stdout)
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
        self.ingest(1)
        finding = f"{self.OLD} is replaced by alpha/ADR-002, but its status is accepted"
        self.assertIn(finding, self.area.miki("check", str(self.main)).stdout)
        self.assertFalse([c for c in self.area.calls() if finding in c])  # the wiki cannot fix a project's file
        self.assertIn({"date": self.area.log()[-1]["date"], "finding": finding, "kind": "project"}, self.area.log())
        calls = len(self.area.calls())
        self.ingest(1)  # settled: not asked again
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



class Shop(MikiTest):
    """A small project with a judge to read it, for the tests of the judge and of settling."""

    def setUp(self) -> None:
        super().setUp()
        self.shop = self.area.root / "shop"
        for name, text in {
            "docs/wiki.md": "# shop\n\nSells feed.\n\n## Uses\n\n- Snowflake — the orders\n",
            "docs/log.md": "# Log\n",
            "docs/status.md": "# Status\n",
            "docs/adr/001-what-the-shop-runs-on.md": "# 1. What the shop runs on\n\n## Status\n\naccepted\n\n## Decision\n\n"
                                                      "Orders in Snowflake, alerts by Slack, keys in Great GUI, payments by Stripe.\n",
            "README.md": "# shop\n\nWe moved off Heroku and do not use it.\n",
            "load.py": "# Loads the orders into Snowflake.\n",
            "app.py": "import slack\n\n\ndef alert(text):\n    slack.WebClient().chat_postMessage(channel='#feed', text=text)\n",  # not on evidence.md: the judge reads it
        }.items():
            (self.shop / name).parent.mkdir(parents=True, exist_ok=True)
            (self.shop / name).write_text(text, encoding="utf-8")
        self.home = self.area.root / "home"
        self.home.mkdir()
        self.judge = self.area.root / "judge"
        self.judge.mkdir()
        self.names(["Heroku", "Slack", "Snowflake"])
        (self.judge / "judge.json").write_text(f'{{"python": "{TESTS / "fake_judge.py"}", "cut": 0.6, "lines": 8}}', encoding="utf-8")

    def names(self, names: list) -> None:
        (self.judge / "names.json").write_text(json.dumps(names), encoding="utf-8")

    def connect(self, wiki) -> None:
        """Connect the shop to a wiki as miki add leaves it: the wiki lists the shop, and the shop's block leads to the wiki."""
        wiki.mkdir(parents=True, exist_ok=True)
        (wiki / "miki.json").write_text(json.dumps({"projects": {"shop": os.path.relpath(self.shop, wiki)}, "ingested": {}}), encoding="utf-8")
        back = os.path.relpath(wiki / "wiki" / "index.md", self.shop)
        (self.shop / "AGENTS.md").write_text(f"<!-- miki:start -->\nThe team wiki is at `{back}`. It names Stripe only as an example.\n<!-- miki:end -->\n", encoding="utf-8")
        if not (wiki / ".git").exists():  # a wiki is a git repo: miki watches it while a project's agent runs
            self.area.git(wiki, "init", "-q", "-b", "main")
            self.area.commit(wiki, "Start")

    def index(self, **env: str):
        return self.area.miki("index", str(self.shop), **{"MIKI_JUDGE": str(self.judge), "HOME": str(self.home), **env})

    def say(self, text: str) -> None:
        with (self.shop / "docs" / "wiki.md").open("a", encoding="utf-8") as page:
            page.write(text)


class Judge(Shop):
    """`miki index` has the judge read the code, and prints what it may use that `## Uses` leaves out."""

    SETTLE = "Settle each one on docs/wiki.md: a line under `## Uses`, or a line under `## Not used` that says why it is named, and where."

    def test_a_thing_the_code_uses_and_the_list_leaves_out_is_printed_with_its_lines(self):
        done = self.index()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(done.stdout.splitlines(), [  # not Snowflake, which is listed, and not Heroku, which is only named
            "docs/wiki.md does not list Slack, which the code may use: app.py:1, app.py:5", self.SETTLE])
        self.assertEqual(done.stderr, "")

    def test_a_line_under_uses_or_under_not_used_settles_it(self):
        for line in ("- Slack — texts the barn alerts\n", "- Alerts (Slack, email) — for the barn\n", "\n## Not used\n\n- Slack — the alert in app.py was never switched on\n"):
            home = (self.shop / "docs" / "wiki.md").read_text(encoding="utf-8")
            self.say(line)
            done = self.index()
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertIn("`## Uses` leaves out nothing the check found, and a decision names each thing on it.", done.stdout)
            (self.shop / "docs" / "wiki.md").write_text(home, encoding="utf-8")

    def test_not_used_needs_a_reason_and_a_thing_is_under_one_heading(self):
        self.say("\n## Not used\n\n- Slack\n- Snowflake — only in a comment\n")
        done = self.index()
        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stdout.splitlines(), [
            "docs/wiki.md has Snowflake under both `## Uses` and `## Not used`",
            "docs/wiki.md has Slack under `## Not used` with no reason: say why it is named, and where"])  # fmt: skip

    def test_the_strongest_five_are_printed_and_the_rest_are_counted(self):
        tools = ["Airflow", "Datadog", "Kafka", "Redis", "Sentry", "Stripe", "Twilio"]
        self.names(tools)
        (self.shop / "app.py").write_text("".join(f"import {tool.lower()}\n" for tool in tools), encoding="utf-8")
        done = self.index()
        self.assertEqual(len(done.stdout.splitlines()), 6, done.stdout)
        self.assertEqual(done.stdout.splitlines()[-1], "2 more wait behind these. " + self.SETTLE)

    def test_what_other_projects_use_is_looked_for_too(self):
        wiki = self.area.root / "team-wiki"
        (wiki / "raw" / "barn" / "docs").mkdir(parents=True)
        (wiki / "raw" / "barn" / "docs" / "wiki.md").write_text("# barn\n\n## Uses\n\n- Great GUI — holds its keys\n", encoding="utf-8")
        self.connect(wiki)
        (self.shop / "keys.sh").write_text("# Reads the token from the Great GUI store.\ngreat-gui secret get shop\n", encoding="utf-8")
        self.say("- Slack — texts the barn alerts\n")
        self.assertEqual(self.index().stdout.splitlines()[0], "docs/wiki.md does not list Great GUI, which the code may use: keys.sh:1")

    def test_a_thing_settled_under_another_spelling_is_settled(self):
        wiki = self.area.root / "team-wiki"
        (wiki / "raw" / "barn" / "docs").mkdir(parents=True)
        (wiki / "raw" / "barn" / "docs" / "wiki.md").write_text(
            "# barn\n\n## Uses\n\n- Great GUI — holds its keys\n- Slack CLI — posts from a script\n", encoding="utf-8")
        self.connect(wiki)
        (self.shop / "keys.sh").write_text("# Reads the token from the Great GUI store.\n# Posts with the Slack CLI.\n", encoding="utf-8")
        self.say("- Slack — texts the barn alerts\n")  # a thing's line settles its command line too
        home = (self.shop / "docs" / "wiki.md").read_text(encoding="utf-8")
        self.assertEqual(self.index().stdout.splitlines(), ["docs/wiki.md does not list Great GUI, which the code may use: keys.sh:1", self.SETTLE])
        (self.shop / "docs" / "wiki.md").write_text(home + "- the-great-gui — holds the keys\n", encoding="utf-8")  # hyphens for spaces, and a leading "the"
        done = self.index()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_an_everyday_tool_on_the_wikis_list_is_never_asked_about(self):
        wiki = self.area.root / "team-wiki"
        wiki.mkdir()
        self.connect(wiki)
        self.names(["Heroku", "Slack", "Snowflake", "uv", "Python 3"])
        (self.shop / "Makefile").write_text("install:\n\tuv sync\n\tpython3 load.py\n", encoding="utf-8")
        self.say("- Slack — texts the barn alerts\n")
        home = (self.shop / "docs" / "wiki.md").read_text(encoding="utf-8")
        self.assertEqual(self.index().returncode, 0)  # a wiki with no tools.md of its own: the kit's list holds
        (wiki / "tools.md").write_text("# Everyday tools\n\n## Tools\n\n- git\n", encoding="utf-8")  # the team's list, without them
        self.assertEqual(sorted(line.split(",")[0] for line in self.index().stdout.splitlines()[:-1]),
                         ["docs/wiki.md does not list Python 3", "docs/wiki.md does not list uv"])
        (self.shop / "docs" / "wiki.md").write_text(home, encoding="utf-8")
        (wiki / "tools.md").write_text("# Everyday tools\n\n## Tools\n\n- uv\n- Python — also Python 3\n", encoding="utf-8")
        done = self.index()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        adr = wiki / "raw" / "team" / "docs" / "adr"  # a thing the team rules out is never everyday
        adr.mkdir(parents=True)
        (adr / "001-one-installer.md").write_text("# 1. One installer\n\n## Status\n\naccepted\n\nNot: uv\n", encoding="utf-8")
        self.assertIn("docs/wiki.md does not list uv", self.index().stdout)

    def test_a_file_git_ignores_is_not_read(self):
        self.area.git(self.shop, "init", "-q", "-b", "main")
        (self.shop / ".gitignore").write_text("app.py\n", encoding="utf-8")
        self.assertEqual(self.index().returncode, 0)

    def test_without_a_judge_the_rest_of_the_report_still_runs(self):
        (self.shop / "docs" / "log.md").unlink()
        for env, said in (({"MIKI_JUDGE": ""}, "No judge is installed here"), ({"MIKI_JUDGE": str(self.area.root / "gone")}, "No judge is installed here")):
            done = self.index(**env)
            self.assertEqual(done.stdout.splitlines(), ["docs/log.md is missing: miki add starts it"])
            self.assertIn(said, done.stderr)
        (self.judge / "judge.json").write_text('{"python": "/usr/bin/false"}', encoding="utf-8")
        done = self.index()
        self.assertEqual(done.stdout.splitlines(), ["docs/log.md is missing: miki add starts it"])
        self.assertIn("did not run, so `## Uses` was checked only against the lines in evidence.md", done.stderr)

    def test_install_tries_the_judge_and_notes_only_one_that_answers(self):
        self.area.start()
        note = self.home / ".config" / "miki" / "judge.json"
        (self.home / ".claude" / "skills").mkdir(parents=True)
        done = self.area.miki("install", str(self.main), str(self.area.root / "gone"), HOME=str(self.home))
        self.assertEqual(done.returncode, 1)
        self.assertFalse(note.exists())
        done = self.area.miki("install", str(self.main), str(self.judge), HOME=str(self.home))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(json.loads(note.read_text(encoding="utf-8")), {"bundle": str(self.judge.resolve())})
        env = {name: value for name, value in self.area.env.items() if name != "MIKI_JUDGE"}  # the noted judge is the one used
        done = subprocess.run([sys.executable, str(TESTS.parent / "miki"), "index", str(self.shop)], capture_output=True, text=True,
                              env={**env, "HOME": str(self.home)})  # fmt: skip
        self.assertEqual(done.stdout.splitlines()[0], "docs/wiki.md does not list Slack, which the code may use: app.py:1, app.py:5")


class Contract(Shop):
    """Where the parts meet: the judge reads the project's own code, and a project writes only to its own wiki."""

    def test_mikis_block_is_not_read_as_the_projects_code(self):
        self.connect(self.area.root / "team-wiki")
        (self.shop / "docs" / "wiki.md").write_text("# shop\n\nSells feed.\n\n## Uses\n\n- Snowflake — the orders\n- Slack — alerts\n"
                                                    "\n## Not used\n\n- Heroku — named in the README as what we moved off\n", encoding="utf-8")  # fmt: skip
        self.names(["Heroku", "Slack", "Snowflake", "Stripe"])
        done = self.index()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)  # Stripe is named only in the block
        with (self.shop / "AGENTS.md").open("a", encoding="utf-8") as agents:
            agents.write("Pay with Stripe.\n")  # the project's own text, after the block
        self.assertIn("does not list Stripe", self.index().stdout)

    def test_a_dotted_name_in_code_names_the_thing(self):
        (self.shop / "load.py").write_text("import pagerduty.events\n", encoding="utf-8")  # the module's first part is the thing
        self.names(["PagerDuty"])  # not on evidence.md: the judge reads it
        self.assertIn("does not list PagerDuty, which the code may use: load.py:1", self.index().stdout)

    def test_a_line_on_the_evidence_list_is_asked_about_with_no_judge(self):
        (self.shop / "load.py").write_text('import snowflake.connector\nimport redisearch\nboto3.client("s3")\n', encoding="utf-8")
        (self.shop / "docs" / "wiki.md").write_text("# shop\n\nSells feed.\n\n## Uses\n\n- Slack — alerts\n", encoding="utf-8")
        done = self.index(MIKI_JUDGE="")
        self.assertIn("docs/wiki.md does not list Snowflake, which the code may use: load.py:1", done.stdout.splitlines())
        self.assertIn("docs/wiki.md does not list Amazon S3, which the code may use: load.py:3", done.stdout.splitlines())  # after a dot
        self.assertNotIn("Redis", done.stdout)  # a whole word only
        self.assertIn("checked only against the lines in evidence.md", done.stderr)

    def test_a_thing_on_uses_needs_a_decision_that_names_it(self):
        self.names(["Heroku", "Slack", "Snowflake"])
        home = "# shop\n\nSells feed.\n\n## Uses\n\n- Snowflake — the orders\n- Slack — alerts\n- Twilio — texts\n"
        (self.shop / "docs" / "wiki.md").write_text(home, encoding="utf-8")
        self.assertEqual(self.index().stdout.splitlines(),
                         ["docs/wiki.md lists Twilio under `## Uses`, and no decision in docs/adr/ names it: write the one that chose it"])
        old = self.shop / "docs" / "adr" / "002-texts-by-twilio.md"
        old.write_text("# 2. Texts by Twilio\n\n## Status\n\nsuperseded\n", encoding="utf-8")
        self.assertIn("no decision that names it is proposed or accepted", self.index().stdout)
        (self.shop / "docs" / "adr" / "003-texts-by-twilio-again.md").write_text("# 3. Twilio again\n\n## Status\n\naccepted\n", encoding="utf-8")
        self.assertEqual(self.index().returncode, 0)

    def test_a_project_no_wiki_lists_writes_to_no_wiki(self):
        wiki = self.area.root / "team-wiki"
        self.connect(wiki)
        (wiki / "miki.json").write_text('{"projects": {}, "ingested": {}}', encoding="utf-8")  # the block leads there, and the wiki does not list it
        (self.home / ".miki").write_text(f"{wiki}\n", encoding="utf-8")  # the wiki this machine uses
        self.names(["Heroku", "Slack", "Snowflake"])
        self.area.git(self.shop, "init", "-q", "-b", "main")
        self.area.commit(self.shop, "Start")
        self.assertIn("does not list Slack", self.index().stdout)
        self.assertFalse((wiki / "flags.jsonl").exists())


class Settle(Shop):
    """`miki settle` has the project's agent settle what the judge flagged, and the wiki's log keeps each flag and its answer."""

    def setUp(self) -> None:
        super().setUp()
        self.wiki = self.area.root / "team-wiki"
        self.connect(self.wiki)
        self.names(["Heroku", "Slack", "Snowflake", "Stripe"])
        (self.shop / "pay.py").write_text("PAY_WITH = 'stripe'\n", encoding="utf-8")  # not on evidence.md: the judge reads it
        self.area.git(self.shop, "init", "-q", "-b", "main")
        self.area.commit(self.shop, "Start")

    def settle(self, **env: str):
        return self.area.miki("settle", str(self.shop), **{"MIKI_JUDGE": str(self.judge), "HOME": str(self.home), **env})

    def flags(self) -> list:
        log = self.wiki / "flags.jsonl"
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []

    def test_one_call_settles_every_flag_and_is_committed_alone(self):
        done = self.settle()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.area.calls(), ["Settle. Slack, Stripe"])
        self.assertEqual(done.stdout.splitlines()[:2], ["Slack: under `## Uses`", "Stripe: under `## Not used`"])
        self.assertEqual(self.area.git(self.shop, "log", "-1", "--format=%s").strip(), "Settle what the check flagged")
        self.assertEqual(self.area.git(self.shop, "show", "--name-only", "--format=", "HEAD").split(),
                         ["docs/adr/002-what-the-stand-in-chose.md", "docs/log.md", "docs/wiki.md"])
        self.assertIn("Settle what the check flagged: Slack under `## Uses`; Stripe under `## Not used`; wrote `docs/adr/002-what-the-stand-in-chose.md`.",
                      self.area.git(self.shop, "show", "HEAD:docs/log.md"))  # miki's line, not the agent's
        self.assertEqual(self.index().returncode, 0)
        done = self.settle()  # again: nothing is flagged, so no agent
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("no agent was started", done.stdout)
        self.assertEqual(len(self.area.calls()), 1)

    def test_a_thing_on_uses_with_no_decision_is_handed_to_the_agent(self):
        home = self.shop / "docs" / "wiki.md"
        home.write_text(home.read_text(encoding="utf-8").replace("## Uses\n\n", "## Uses\n\n- Twilio — texts the buyer\n"), encoding="utf-8")
        self.area.commit(self.shop, "Text the buyer")
        before = self.area.head(self.shop)
        done = self.settle(FAKE_NO_DECISION="1")  # an agent that writes no decision leaves the gap, and says so
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("lists Twilio under `## Uses`, and no decision in docs/adr/ names it", done.stdout)
        self.assertEqual(self.area.head(self.shop), before)  # nothing the check rejects is committed
        self.assertIn("has changes not committed, so no agent was started", self.settle().stdout)  # a retry does not take it as done
        self.area.git(self.shop, "checkout", "-q", "--", ".")  # the person puts it back
        self.area.git(self.shop, "clean", "-fdq", "--", "docs")
        done = self.settle()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.area.calls(), ["Settle. Slack, Stripe, decide Twilio", "Settle. Slack, Stripe, decide Twilio"])
        self.assertIn("Twilio", (self.shop / "docs" / "adr" / "002-what-the-stand-in-chose.md").read_text(encoding="utf-8"))
        self.assertEqual(self.index().returncode, 0)

    def test_the_log_keeps_each_flag_once_and_then_how_it_was_settled(self):
        (self.shop / "notes.txt").write_text("We page through PagerDuty.\n", encoding="utf-8")  # not committed
        self.names(["Heroku", "Slack", "Snowflake", "Stripe", "PagerDuty"])
        self.index()
        self.index()
        first = self.flags()
        self.assertEqual(sorted((line["kind"], line["name"]) for line in first), [("flag", "PagerDuty"), ("flag", "Slack"), ("flag", "Stripe")])
        slack = next(line for line in first if line["name"] == "Slack")
        self.assertEqual((slack["project"], slack["score"], [line["file"] for line in slack["lines"]]), ("shop", 0.9, ["app.py", "app.py"]))
        self.assertIn("import slack", slack["lines"][0]["text"])
        self.assertNotIn("text", next(line for line in first if line["name"] == "PagerDuty")["lines"][0])  # its file is not committed
        (self.shop / "notes.txt").unlink()
        self.settle()
        self.assertEqual([(line["name"], line["how"]) for line in self.flags()[3:]], [("PagerDuty", "gone"), ("Slack", "uses"), ("Stripe", "not used")])

    def test_a_thing_the_agent_could_not_tell_is_left_open(self):
        self.names(["Heroku", "Slack", "Snowflake", "Stripe", "Unsure"])
        (self.shop / "x.py").write_text("import unsure\n", encoding="utf-8")
        self.area.commit(self.shop, "Import unsure")  # the check reads what is committed
        before = self.area.head(self.shop)
        done = self.settle()
        self.assertEqual(done.returncode, 1)
        self.assertIn("Unsure: left open", done.stdout.splitlines())
        self.assertIn("Unsure is left open, for you to settle.", done.stdout)
        self.assertEqual(self.area.head(self.shop), before)  # a settle the check still rejects is not committed
        self.assertEqual([line["name"] for line in self.flags() if line["kind"] == "settled"], [])  # nor learned from

    def test_an_agent_that_changes_another_file_has_nothing_committed(self):
        before = self.area.head(self.shop)
        done = self.settle(FAKE_STRAY="1")
        self.assertEqual(done.returncode, 1)
        self.assertIn("The agent also changed stray.txt, which it may not. Nothing was written.", done.stdout)
        self.assertEqual(self.area.head(self.shop), before)

    def test_an_ingest_commits_the_log_in_the_wiki(self):
        self.area.start()
        (self.home / ".miki").write_text(f"{self.main}\n", encoding="utf-8")
        self.index()
        self.ingest(HOME=str(self.home))
        self.assertIn("flags.jsonl", self.area.git(self.main, "ls-files").split())
        self.assertEqual(self.area.git(self.main, "status", "--porcelain", "--", "flags.jsonl"), "")


class FailSafe(Shop):
    """What miki writes is safe when a step goes wrong: an agent that writes where it may not, git that refuses,
    a change not yet committed, a name that clashes. Each case here is one a review found open."""

    def setUp(self) -> None:
        super().setUp()
        self.area.git(self.shop, "init", "-q", "-b", "main")
        self.area.commit(self.shop, "Start")

    def test_a_project_called_docs_or_a_second_one_of_a_name_or_no_repo_is_refused(self):
        self.area.start()
        for folder in ("docs", "other/alpha"):
            repo = self.area.root / folder
            repo.mkdir(parents=True)
            self.area.git(repo, "init", "-q")
            done = self.area.miki("add", str(self.main), str(repo))
            self.assertNotEqual(done.returncode, 0)
            self.assertNotIn(f'"{repo.name}": "{os.path.relpath(repo, self.main)}"', (self.main / "miki.json").read_text(encoding="utf-8"))
        bare = self.area.root / "bare"
        bare.mkdir()
        self.assertIn("is not the top of a git repo", self.area.miki("add", str(self.main), str(bare)).stderr)

    def test_an_ingest_agent_that_changes_a_source_has_nothing_committed(self):
        self.area.start()
        before = self.area.head(self.main)
        done = self.area.miki("ingest", str(self.main), FAKE_EDIT_RAW="1")
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("which it may not. Nothing was written.", done.stdout)
        self.assertEqual(self.area.head(self.main), before)
        self.assertNotIn("Edited by the agent", "".join(p.read_text(encoding="utf-8") for p in (self.main / "raw").rglob("*.md")))

    def test_a_commit_git_refuses_stops_miki(self):
        self.connect(self.area.root / "team-wiki")
        hook = self.shop / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\necho no commits today >&2\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        done = self.area.miki("settle", str(self.shop), MIKI_JUDGE=str(self.judge), HOME=str(self.home))
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("git refused to commit", done.stderr)
        self.assertNotIn("committed: Settle", done.stdout)

    def test_a_settle_agent_that_rewrites_a_file_already_changed_has_nothing_committed(self):
        self.connect(self.area.root / "team-wiki")
        (self.shop / "app.py").write_text("import slack\n# being edited\n", encoding="utf-8")  # a change of the person's own
        before = self.area.head(self.shop)
        done = self.area.miki("settle", str(self.shop), MIKI_JUDGE=str(self.judge), HOME=str(self.home), FAKE_STRAY="app.py")
        self.assertEqual(done.returncode, 1)
        self.assertIn("The agent also changed app.py, which it may not.", done.stdout)
        self.assertEqual(self.area.head(self.shop), before)

    def test_a_line_not_yet_committed_is_never_kept_in_the_log(self):
        wiki = self.area.root / "team-wiki"
        self.connect(wiki)
        (self.shop / "app.py").write_text("import slack\nKEY = 'not committed'\nslack.WebClient()\n", encoding="utf-8")
        self.index()
        flags = [json.loads(line) for line in (wiki / "flags.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([line.get("text") for one in flags for line in one["lines"] if line["file"] == "app.py"], [None, None])

    def test_certain_use_under_not_used_is_flagged(self):
        (self.shop / "post.py").write_text("import slack_sdk\n", encoding="utf-8")
        self.say("- GitLab — runs the tests\n\n## Not used\n\n- Slack — only named\n")
        self.assertIn("docs/wiki.md has Slack under `## Not used`, and the code uses it for certain: post.py:1", self.index().stdout)
        home = self.shop / "docs" / "wiki.md"
        home.write_text(home.read_text(encoding="utf-8").replace("- Slack — only named", "- Slack — sample code in post.py, for the docs"), encoding="utf-8")
        self.assertNotIn("Slack under", self.index().stdout)  # the reason says where the line is

    def test_a_comment_is_not_evidence(self):
        (self.shop / "post.py").write_text("# import stripe, one day\n", encoding="utf-8")
        self.assertNotIn("Stripe", self.index(MIKI_JUDGE="").stdout)

    def test_a_decision_git_ignores_or_with_no_status_does_not_count(self):
        self.say("- Twilio — texts\n")
        adr = self.shop / "docs" / "adr"
        (adr / "002-texts.md").write_text("# 2. Texts\n\n## Status\n\ndecided\n\nTwilio sends them.\n", encoding="utf-8")
        self.assertIn("lists Twilio under `## Uses`, and no decision that names it is proposed or accepted", self.index().stdout)
        (adr / "002-texts.md").unlink()
        (self.shop / ".gitignore").write_text("docs/adr/003-private.md\n", encoding="utf-8")
        (adr / "003-private.md").write_text("# 3. Private\n\n## Status\n\naccepted\n\nTwilio sends them.\n", encoding="utf-8")
        self.assertIn("lists Twilio under `## Uses`, and no decision in docs/adr/ names it", self.index().stdout)

    def test_a_judge_that_answers_out_of_range_is_not_believed(self):
        done = self.index(FAKE_JUDGE_BAD="1")
        self.assertIn("did not run", done.stderr)
        self.assertIn("not a number from 0 to 1", done.stderr)

    def test_the_list_of_pages_shows_what_is_committed(self):
        self.area.start()
        alpha_adr = self.alpha / "docs" / "adr" / "0001-read-orders-through-a-view.md"
        text = alpha_adr.read_text(encoding="utf-8")
        alpha_adr.write_text(text.replace("# ", "# Not committed: ", 1), encoding="utf-8")
        self.area.miki("sync", str(self.main))
        committed_home = self.area.git(self.alpha, "show", "HEAD:docs/wiki.md")
        self.assertNotIn("Not committed:", committed_home)

    def test_describing_a_project_leaves_a_draft_decision_alone(self):
        draft = self.alpha / "docs" / "adr" / "0002-a-draft.md"
        draft.write_text("# 2. A draft\n\n## Status\n\nproposed\n", encoding="utf-8")  # the person's, not yet committed
        self.assertEqual(self.area.miki("init", str(self.main)).returncode, 0)
        done = self.area.miki("add", str(self.main), str(self.alpha))
        self.assertEqual(done.returncode, 1)  # connected, and not described: no agent writes beside a person's draft
        self.assertIn("docs/adr/0002-a-draft.md has changes not committed, so no agent was asked", done.stdout)
        self.assertEqual(self.area.calls(), [])
        self.assertEqual(draft.read_text(encoding="utf-8"), "# 2. A draft\n\n## Status\n\nproposed\n")

    def test_a_python_project_name_must_be_a_package_name(self):
        self.area.start()
        done = self.area.miki("new", str(self.main), str(self.area.root / "2026-feed"), "python-cli", "")
        self.assertEqual(done.returncode, 2)
        self.assertIn("cannot be a Python package name", done.stdout)

    def test_check_fails_when_it_finds_something_and_a_number_is_a_whole_word(self):
        self.area.start()
        self.ingest()
        page = self.main / "wiki" / "alpha.md"
        source = next(p for p in sorted((self.main / "raw" / "alpha").rglob("*.md")) if re.search(r"\b[A-Z]-\d+\b", p.read_text(encoding="utf-8")))
        word = re.search(r"\b([A-Z]-\d+)\b", source.read_text(encoding="utf-8")).group(1)
        page.write_text(page.read_text(encoding="utf-8") + f"\n- `{word}0` is the id. ({source.relative_to(self.main).as_posix()})\n", encoding="utf-8")
        done = self.area.miki("check", str(self.main))
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn(f"`{word}0`", done.stdout)


class Reviewed(Shop):
    """The shop as a git repo, and the helpers the cases outside reviews found use."""

    def setUp(self) -> None:
        super().setUp()
        self.area.git(self.shop, "init", "-q", "-b", "main")
        self.area.commit(self.shop, "Start")

    def by_pull_request(self) -> Path:
        wiki = self.area.root / "team-wiki"
        self.connect(wiki)
        data = json.loads((wiki / "miki.json").read_text(encoding="utf-8"))
        data["by_pull_request"] = ["shop"]
        (wiki / "miki.json").write_text(json.dumps(data), encoding="utf-8")
        self.area.commit(wiki, "By pull request")
        self.area.commit(self.shop, "Connect")
        remote = self.area.root / "shop-remote.git"
        self.area.git(self.area.root, "init", "-q", "--bare", str(remote))
        self.area.git(self.shop, "remote", "add", "origin", str(remote))
        self.area.git(self.shop, "push", "-q", "-u", "origin", "main")
        return wiki

    def repo(self, name: str, files: dict) -> Path:
        repo = self.area.root / name
        for rel, text in files.items():
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_text(text, encoding="utf-8")
        self.area.git(repo, "init", "-q", "-b", "main")
        self.area.commit(repo, "Start")
        return repo


class SecondReview(Reviewed):
    """Each case here is one a second outside review found open: a hole in a check, or a write that was not safe."""

    def test_a_name_that_is_docs_in_any_case_or_leads_outside_is_refused(self):
        self.area.start()
        docs = self.repo("Docs", {"README.md": "# Docs\n"})
        self.assertNotEqual(self.area.miki("add", str(self.main), str(docs)).returncode, 0)
        data = json.loads((self.main / "miki.json").read_text(encoding="utf-8"))
        self.assertNotIn("Docs", data["projects"])
        data["projects"]["../escape"] = data["projects"]["alpha"]
        (self.main / "miki.json").write_text(json.dumps(data), encoding="utf-8")
        done = self.area.miki("sync", str(self.main))
        self.assertIn("miki.json has a project", done.stdout)
        self.assertFalse((self.main / "escape").exists())

    def test_a_linked_agents_file_is_never_written_through(self):
        self.area.start()
        outside = self.area.root / "outside.md"
        outside.write_text("Someone else's file.\n", encoding="utf-8")
        gamma = self.repo("gamma", {"README.md": "# gamma\n"})
        (gamma / "AGENTS.md").symlink_to(outside)
        self.area.commit(gamma, "Link the rules")
        self.assertNotEqual(self.area.miki("add", str(self.main), str(gamma)).returncode, 0)
        self.assertEqual(outside.read_text(encoding="utf-8"), "Someone else's file.\n")

    def test_a_folder_that_is_not_a_wiki_is_left_alone(self):
        folder = self.area.root / "not-a-wiki"
        folder.mkdir()
        for command in ("ingest", "sync", "check"):
            done = self.area.miki(command, str(folder))
            self.assertNotEqual(done.returncode, 0, command)
        self.assertEqual(list(folder.iterdir()), [])

    def test_a_template_name_that_leads_outside_is_refused(self):
        self.area.start()
        for kind in (".", "..", "python-cli/.."):
            target = self.area.root / f"made-{len(kind)}"
            done = self.area.miki("new", str(self.main), str(target), kind, "")
            self.assertNotEqual(done.returncode, 0, kind)
            self.assertFalse(target.exists(), kind)

    def test_a_file_the_agent_overwrote_is_put_back_as_the_person_left_it(self):
        self.connect(self.area.root / "team-wiki")
        (self.shop / "app.py").write_text("import slack\n# being edited\n", encoding="utf-8")
        done = self.area.miki("settle", str(self.shop), MIKI_JUDGE=str(self.judge), HOME=str(self.home), FAKE_STRAY="app.py")
        self.assertEqual(done.returncode, 1)
        self.assertEqual((self.shop / "app.py").read_text(encoding="utf-8"), "import slack\n# being edited\n")
        self.assertFalse((self.shop / "stray.txt").exists())

    def test_an_ingest_never_mixes_an_agent_s_change_with_a_person_s(self):
        self.area.start()
        before = self.area.head(self.main)
        (self.main / "wiki" / "draft.txt").write_text("A person's draft.\n", encoding="utf-8")
        done = self.ingest(1)
        self.assertIn("wiki/draft.txt has changes not committed, so no ingest was started", done.stdout)
        self.assertEqual((self.area.head(self.main), self.area.calls()), (before, []))

    def test_an_ingest_git_refuses_records_nothing_as_read(self):
        self.area.start()
        before = (self.main / "miki.json").read_text(encoding="utf-8")
        hook = self.main / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        self.assertNotEqual(self.area.miki("ingest", str(self.main)).returncode, 0)
        self.assertEqual((self.main / "miki.json").read_text(encoding="utf-8"), before)

    def test_a_description_that_fails_or_leaves_out_what_the_code_uses_fails_add(self):
        self.area.start()
        gamma = self.repo("gamma", {"README.md": "# gamma\n", "load.py": "import snowflake.connector\n"})
        done = self.area.miki("add", str(self.main), str(gamma))  # the stand-in writes `## Uses` with nothing under it
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("the check found what the description leaves out, so its agent settles that too", done.stdout)
        self.assertEqual([c.split(".")[0] for c in self.area.calls()][-1:], ["Settle"])
        home = self.area.git(gamma, "show", "HEAD:docs/wiki.md")  # the description and what settled it, in one checked commit
        self.assertIn("A stand-in project.", home)
        self.assertIn("- Snowflake", home)
        self.assertEqual(self.area.git(gamma, "status", "--porcelain"), "")
        delta = self.repo("delta", {"README.md": "# delta\n"})
        self.assertEqual(self.area.miki("add", str(self.main), str(delta), MIKI_AGENT="false").returncode, 1)

    def forget_slack(self) -> None:
        """The shop's one decision no longer names Slack, so a Slack the agent puts under `## Uses` needs one."""
        adr = self.shop / "docs" / "adr" / "001-what-the-shop-runs-on.md"
        adr.write_text(adr.read_text(encoding="utf-8").replace("alerts by Slack, ", ""), encoding="utf-8")
        self.area.commit(self.shop, "No Slack")

    def test_settle_commits_nothing_the_check_still_rejects(self):
        self.connect(self.area.root / "team-wiki")
        self.forget_slack()
        before = self.area.head(self.shop)
        done = self.area.miki("settle", str(self.shop), MIKI_JUDGE=str(self.judge), HOME=str(self.home), FAKE_NO_DECISION="1")
        self.assertEqual(done.returncode, 1)
        self.assertIn("no decision in docs/adr/ names it", done.stdout)
        self.assertEqual(self.area.head(self.shop), before)

    def test_a_decision_not_yet_committed_does_not_count_for_a_commit(self):
        self.connect(self.area.root / "team-wiki")
        self.forget_slack()
        draft = self.shop / "docs" / "adr" / "002-a-draft.md"
        draft.write_text("# 2. A draft\n\n## Status\n\nproposed\n\nSlack sends the alerts.\n", encoding="utf-8")  # the person's
        before = self.area.head(self.shop)
        done = self.area.miki("settle", str(self.shop), MIKI_JUDGE=str(self.judge), HOME=str(self.home), FAKE_NO_DECISION="1")
        self.assertIn("docs/adr/002-a-draft.md has changes not committed, so no agent was started", done.stdout)
        self.assertEqual((self.area.head(self.shop), self.area.calls()), (before, []))

    def test_a_reason_under_not_used_names_the_file_itself(self):
        (self.shop / "post.py").write_text("import slack_sdk\n", encoding="utf-8")
        self.say("\n## Not used\n\n- Slack — sample code in tests/post.py\n")
        self.assertIn("has Slack under `## Not used`, and the code uses it for certain: post.py:1", self.index().stdout)

    def test_a_passing_mention_under_uses_does_not_settle_certain_use(self):
        (self.shop / "post.py").write_text("import slack_sdk\n", encoding="utf-8")
        self.say("- GitLab — we moved here from Slack\n")
        self.assertIn("does not list Slack", self.index(MIKI_JUDGE="").stdout)

    def test_a_requirements_file_counts_and_a_comment_at_the_end_does_not(self):
        (self.shop / "requirements.txt").write_text("snowflake-connector-python==3.12\n", encoding="utf-8")
        (self.shop / "pay.py").write_text("enabled = False  # import stripe later\n", encoding="utf-8")
        home = self.shop / "docs" / "wiki.md"
        home.write_text(home.read_text(encoding="utf-8").replace("- Snowflake — the orders\n", ""), encoding="utf-8")
        out = self.index(MIKI_JUDGE="").stdout
        self.assertIn("does not list Snowflake", out)
        self.assertNotIn("Stripe", out)

    def test_a_number_on_a_page_is_checked_as_a_whole_word_both_ways(self):
        self.area.start()
        note = self.alpha / "docs" / "notes" / "orders.md"
        note.write_text(note.read_text(encoding="utf-8").replace("F-1", "F-10"), encoding="utf-8")
        self.area.commit(self.alpha, "A longer id")
        self.ingest()
        page = self.main / "wiki" / "alpha.md"
        page.write_text(page.read_text(encoding="utf-8") + "\n- `F-1` is the id. (raw/alpha/docs/notes/orders.md)\n", encoding="utf-8")
        self.assertIn("`F-1`", self.area.miki("check", str(self.main)).stdout)

    def test_a_fact_a_page_dropped_stays_a_finding(self):
        self.area.start()
        self.ingest()
        page = self.main / "wiki" / "alpha.md"
        page.write_text("".join(line for line in page.read_text(encoding="utf-8").splitlines(True) if "F-1" not in line), encoding="utf-8")
        done = self.area.miki("check", str(self.main))
        self.assertIn("`F-1`, which the wiki stated before and does not now", done.stdout)

    def test_miki_s_own_pages_are_checked_too(self):
        self.area.start()
        self.ingest()
        (self.main / "wiki" / "decisions.md").write_text("# Decisions\n\nNone.\n", encoding="utf-8")
        (self.main / "wiki" / "projects" / "alpha.md").unlink()
        found = self.area.miki("check", str(self.main)).stdout
        self.assertIn("wiki/decisions.md is not what miki writes from raw/", found)
        self.assertIn("wiki/projects/alpha.md is missing", found)

    def test_a_team_rule_out_reaches_an_everyday_tool_s_other_names(self):
        wiki = self.area.root / "team-wiki"
        self.connect(wiki)
        rule = wiki / "raw" / "team" / "docs" / "adr" / "001-no-pipx.md"
        rule.parent.mkdir(parents=True)
        rule.write_text("# 1. No pipx\n\n## Status\n\naccepted\n\nNot: pipx\n", encoding="utf-8")
        self.names(["Heroku", "Slack", "Snowflake", "pipx"])
        (self.shop / "setup.sh").write_text("pipx install ruff\npipx run black .\n", encoding="utf-8")
        self.say("- Slack — the alerts\n")
        self.assertIn("does not list pipx", self.index().stdout)

    def test_a_team_rule_a_project_decision_replaced_no_longer_holds(self):
        wiki = self.area.root / "team-wiki"
        self.connect(wiki)
        for path, text in {"raw/team/docs/adr/001-no-pixi.md": "# 1. No pixi\n\n## Status\n\naccepted\n\nNot: pixi\n",
                           "raw/shop/docs/adr/002-pixi.md": "# 2. Pixi after all\n\n## Status\n\naccepted\n\nSupersedes: team/ADR-001\n"}.items():
            (wiki / path).parent.mkdir(parents=True, exist_ok=True)
            (wiki / path).write_text(text, encoding="utf-8")
        tools = wiki / "tools.md"
        tools.write_text("# Tools\n\n## Tools\n\n- pixi — environments\n", encoding="utf-8")
        self.names(["Heroku", "Slack", "Snowflake", "pixi"])
        (self.shop / "env.sh").write_text("pixi install\npixi run test\n", encoding="utf-8")
        self.say("- Slack — the alerts\n")
        self.assertNotIn("pixi", self.index().stdout)  # an everyday tool again: the rule out was replaced

    def test_a_status_page_with_no_headings_shows_its_list(self):
        self.area.start()
        (self.alpha / "docs" / "status.md").write_text("# Status\n\nWhat is open.\n\n- Ship N-7.\n", encoding="utf-8")
        self.area.commit(self.alpha, "Open work")
        self.ingest()
        page = (self.main / "wiki" / "status.md").read_text(encoding="utf-8")
        part = page.split("## alpha", 1)[1].split("\n## ", 1)[0]
        self.assertIn("- Ship N-7.", part)
        self.assertNotIn("What is open.", part)

    def test_a_project_whose_block_leads_to_another_wiki_is_not_read(self):
        self.area.start()
        agents = self.alpha / "AGENTS.md"
        agents.write_text(re.sub(r"`[^`]*index\.md`", "`../elsewhere/wiki/index.md`", agents.read_text(encoding="utf-8")), encoding="utf-8")
        self.area.commit(self.alpha, "Move to another wiki")
        self.assertIn("alpha: its AGENTS.md does not lead to this wiki", self.area.miki("sync", str(self.main)).stdout)

    def test_a_settle_after_index_commits_its_answers(self):
        self.connect(self.area.root / "team-wiki")
        self.index()  # writes the list of pages and leaves it for the commit
        done = self.area.miki("settle", str(self.shop), MIKI_JUDGE=str(self.judge), HOME=str(self.home))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.area.git(self.shop, "log", "-1", "--format=%s").strip(), "Settle what the check flagged")

    def test_a_wiki_whose_remote_has_its_branch_with_no_upstream_is_pushed(self):
        self.area.start()
        self.area.git(self.area.root, "init", "-q", "--bare", "wiki-remote.git")
        self.area.git(self.main, "remote", "add", "origin", str(self.area.root / "wiki-remote.git"))
        self.area.git(self.main, "push", "-q", "origin", "main")  # no -u: no upstream
        self.assertIn("wiki: pushed to its remote.", self.ingest().stdout)
        self.assertEqual(self.area.git(self.area.root / "wiki-remote.git", "rev-parse", "main").strip(), self.area.head(self.main))

    def test_a_project_that_cannot_be_read_is_not_called_missing_a_command(self):
        self.area.start()
        home = self.alpha / "docs" / "wiki.md"
        home.write_text(home.read_text(encoding="utf-8").replace("## Uses\n", "## Uses\n\n- beta (`beta run`) — the orders\n", 1), encoding="utf-8")
        (self.area.root / "beta").rename(self.area.root / "beta-moved")
        out = self.area.miki("index", str(self.alpha)).stdout
        self.assertIn("git could not read", out)
        self.assertNotIn("which is not in beta's committed files", out)

    def test_a_home_page_index_starts_is_checked_on_the_same_run(self):
        bare = self.repo("bare", {"docs/log.md": "# Log\n", "docs/status.md": "# Status\n"})
        first = self.area.miki("index", str(bare))
        self.assertEqual(first.returncode, 1, first.stdout)
        self.assertIn("docs/wiki.md has no `## Uses`", first.stdout)

    def test_a_copy_the_wiki_ignores_still_reaches_its_commit(self):
        self.area.start()
        (self.main / ".gitignore").write_text("*.pdf\n", encoding="utf-8")
        (self.alpha / "docs" / "spec.pdf").write_bytes(b"%PDF-1.4 not really\n")
        self.area.commit(self.alpha, "A spec")
        self.ingest()
        self.assertIn("raw/alpha/docs/spec.pdf", self.area.git(self.main, "ls-files").split())
    def test_a_file_git_is_told_not_to_watch_still_keeps_its_text_out_of_the_log(self):
        wiki = self.area.root / "team-wiki"
        self.connect(wiki)
        self.area.git(self.shop, "update-index", "--assume-unchanged", "app.py")
        (self.shop / "app.py").write_text("import slack\nKEY = 'not committed'\nslack.WebClient()\n", encoding="utf-8")
        self.index()
        flags = [json.loads(line) for line in (wiki / "flags.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([line.get("text") for one in flags for line in one["lines"] if line["file"] == "app.py"], [None, None])


class ThirdReview(Reviewed):
    """Each case here is one a third outside review found open, most of them a failure followed by a retry."""

    def settle(self, **env: str):
        return self.area.miki("settle", str(self.shop), **{"MIKI_JUDGE": str(self.judge), "HOME": str(self.home), **env})

    def test_a_project_inside_the_wiki_is_never_read_or_removed(self):
        self.area.start()
        inside = self.repo("wiki/raw/gamma", {"README.md": "# gamma\n", "docs/wiki.md": "# gamma\n\n## Uses\n"})
        self.assertNotEqual(self.area.miki("add", str(self.main), str(inside)).returncode, 0)
        data = json.loads((self.main / "miki.json").read_text(encoding="utf-8"))
        data["projects"]["gamma"] = "raw/gamma"
        (self.main / "miki.json").write_text(json.dumps(data), encoding="utf-8")
        self.area.miki("sync", str(self.main))
        self.assertTrue((inside / ".git").exists())
        self.assertEqual(self.area.git(inside, "log", "--format=%s").strip(), "Start")

    def test_raw_as_a_link_is_never_written_through(self):
        self.area.start()
        elsewhere = self.area.root / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "keep.md").write_text("Keep me.\n", encoding="utf-8")
        shutil.rmtree(self.main / "raw")
        (self.main / "raw").symlink_to(elsewhere)
        self.assertNotEqual(self.area.miki("sync", str(self.main)).returncode, 0)
        self.assertEqual(sorted(p.name for p in elsewhere.iterdir()), ["keep.md"])

    def test_docs_as_a_link_is_never_written_through(self):
        elsewhere = self.area.root / "elsewhere"
        elsewhere.mkdir()
        gamma = self.repo("gamma", {"README.md": "# gamma\n"})
        (gamma / "docs").symlink_to(elsewhere)
        self.area.miki("index", str(gamma))
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_an_agent_that_swaps_a_file_for_a_link_writes_nothing_outside(self):
        self.connect(self.area.root / "team-wiki")
        outside = self.area.root / "outside.md"
        outside.write_text("Someone else's file.\n", encoding="utf-8")
        (self.shop / "app.py").write_text("import slack\n# being edited\n", encoding="utf-8")
        self.assertEqual(self.settle(FAKE_LINK="app.py").returncode, 1)
        self.assertEqual(outside.read_text(encoding="utf-8"), "Someone else's file.\n")
        self.assertEqual((self.shop / "app.py").read_text(encoding="utf-8"), "import slack\n# being edited\n")

    def test_an_agent_that_fails_leaves_nothing_for_the_next_run_to_accept(self):
        self.connect(self.area.root / "team-wiki")
        self.area.commit(self.shop, "Connect")
        before = (self.shop / "docs" / "wiki.md").read_text(encoding="utf-8")
        self.assertEqual(self.settle(FAKE_FAIL="1").returncode, 1)
        self.assertEqual((self.shop / "docs" / "wiki.md").read_text(encoding="utf-8"), before)
        self.assertEqual(self.area.git(self.shop, "status", "--porcelain"), "")
        self.assertEqual(self.settle().returncode, 0)
        self.assertEqual(len(self.area.calls()), 2)  # asked again: the failed answers were not taken

    def test_a_fact_a_page_dropped_stays_owed_after_a_repair_that_did_not_restore_it(self):
        self.area.start()
        self.ingest()
        page = self.main / "wiki" / "alpha.md"
        page.write_text("".join(line for line in page.read_text(encoding="utf-8").splitlines(True) if "F-1" not in line), encoding="utf-8")
        self.area.commit(self.main, "A bad edit")
        for _ in range(2):
            self.ingest(1, MIKI_AGENT="true")  # an agent that changes nothing
        self.assertIn("which the wiki stated before and does not now", self.area.miki("check", str(self.main)).stdout)

    def test_a_refused_ingest_commit_leaves_nothing_staged(self):
        self.area.start()
        hook = self.main / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        self.area.miki("ingest", str(self.main))
        self.assertEqual(self.area.git(self.main, "diff", "--cached", "--name-only"), "")

    def test_a_person_s_change_to_the_wiki_s_rules_is_not_overwritten(self):
        self.area.start()
        agents = self.main / "AGENTS.md"
        agents.write_text(agents.read_text(encoding="utf-8") + "\nA rule of the team's own.\n", encoding="utf-8")
        self.ingest(1)
        self.assertIn("A rule of the team's own.", agents.read_text(encoding="utf-8"))

    def test_a_page_not_yet_committed_is_never_named_in_a_commit(self):
        self.connect(self.area.root / "team-wiki")
        self.area.commit(self.shop, "Connect")
        (self.shop / "docs" / "notes").mkdir()
        (self.shop / "docs" / "notes" / "private.md").write_text("# A private draft\n", encoding="utf-8")
        self.index()
        self.settle()
        self.assertNotIn("private", self.area.git(self.shop, "show", "HEAD:docs/wiki.md"))

    def test_an_agent_may_not_write_a_folder_its_patterns_seem_to_allow_or_the_wiki(self):
        self.connect(self.area.root / "team-wiki")
        self.area.commit(self.shop, "Connect")
        for stray in ("docs/adr/1-folder/unrelated.md", str(self.area.root / "team-wiki" / "evidence.md")):
            before = self.area.head(self.shop)
            done = self.settle(FAKE_STRAY=stray)
            self.assertEqual(done.returncode, 1, stray)
            self.assertIn("which it may not" if stray.startswith("docs") else "changed while the agent ran", done.stdout)
            self.assertEqual(self.area.head(self.shop), before)
        self.assertEqual(self.area.git(self.area.root / "team-wiki", "log", "--format=%s").strip(), "Start")  # said and left, never committed
        self.assertFalse((self.shop / "docs" / "adr" / "1-folder" / "unrelated.md").exists())

    def test_no_agent_runs_where_git_cannot_say_what_it_changed(self):
        loose = self.area.root / "loose"
        (loose / "docs").mkdir(parents=True)
        (loose / "docs" / "wiki.md").write_text("# loose\n\n## Uses\n", encoding="utf-8")
        (loose / "app.py").write_text("import slack\n", encoding="utf-8")
        done = self.area.miki("settle", str(loose), MIKI_JUDGE=str(self.judge), HOME=str(self.home))
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(self.area.calls(), [])

    def test_a_linked_decision_counts_for_nothing(self):
        self.say("- Twilio — texts\n")
        outside = self.area.root / "decision.md"
        outside.write_text("# 2. Texts\n\n## Status\n\naccepted\n\nTwilio sends them.\n", encoding="utf-8")
        (self.shop / "docs" / "adr" / "002-texts.md").symlink_to(outside)
        self.assertIn("lists Twilio under `## Uses`, and no decision in docs/adr/ names it", self.index().stdout)

    def test_a_folder_with_a_stray_miki_json_is_not_a_wiki(self):
        folder = self.area.root / "stray"
        folder.mkdir()
        (folder / "miki.json").write_text("{}", encoding="utf-8")
        (folder / "AGENTS.md").write_text("Mine.\n", encoding="utf-8")
        self.area.git(folder, "init", "-q", "-b", "main")
        self.assertNotEqual(self.area.miki("ingest", str(folder)).returncode, 0)
        self.assertEqual((folder / "AGENTS.md").read_text(encoding="utf-8"), "Mine.\n")

    def test_certain_use_is_settled_by_its_own_name_and_file_only(self):
        (self.shop / "post.py").write_text("import slack_sdk\n", encoding="utf-8")
        self.say("- Slack Archive — old reports\n")
        self.assertIn("does not list Slack", self.index(MIKI_JUDGE="").stdout)
        home = self.shop / "docs" / "wiki.md"
        home.write_text(home.read_text(encoding="utf-8").replace("- Slack Archive — old reports\n", "\n## Not used\n\n- Slack — sample only in post.py.example\n"), encoding="utf-8")
        self.assertIn("has Slack under `## Not used`, and the code uses it for certain", self.index(MIKI_JUDGE="").stdout)

    def test_a_number_in_a_source_s_file_name_proves_nothing(self):
        self.area.start()
        (self.alpha / "docs" / "notes" / "revision-100.md").write_text("# Cost\n\nThe cost is 5 cents.\n", encoding="utf-8")
        self.area.commit(self.alpha, "A cost")
        self.ingest()
        page = self.main / "wiki" / "alpha.md"
        page.write_text(page.read_text(encoding="utf-8") + "\n- The cost is 10 cents. (raw/alpha/docs/notes/revision-100.md)\n", encoding="utf-8")
        self.assertIn("`10`", self.area.miki("check", str(self.main)).stdout)

    def test_miki_s_pages_missing_is_a_finding(self):
        self.area.start()
        self.ingest()
        for page in ("status.md", "decisions.md"):
            (self.main / "wiki" / page).unlink()
        found = self.area.miki("check", str(self.main)).stdout
        self.assertIn("wiki/status.md is missing", found)
        self.assertIn("wiki/decisions.md is missing", found)

    def test_a_name_with_a_space_or_a_hash_still_leads_to_its_page(self):
        self.area.start()
        (self.alpha / "docs" / "notes" / "old screens.md").write_text("# Old screens\n\nS-4 is the old screen.\n", encoding="utf-8")
        (self.alpha / "docs" / "report#1.md").write_text("# Report one\n", encoding="utf-8")
        self.area.commit(self.alpha, "Two odd names")
        index = self.area.miki("index", str(self.alpha))
        self.assertNotIn("leads nowhere", index.stdout)
        self.ingest()
        self.assertNotIn("old screens.md is a note, which no wiki page cites", self.area.miki("check", str(self.main)).stdout)

    def test_one_thing_one_name(self):
        wiki = self.area.root / "team-wiki"
        self.connect(wiki)
        (self.judge / "judge.json").write_text(f'{{"python": "{TESTS / "fake_judge.py"}", "cut": 0.6, "lines": 8, "aliases": {{"Amazon S3": ["s3"]}}}}', encoding="utf-8")
        (self.shop / "store.py").write_text('client("s3")\n', encoding="utf-8")
        self.say("- AWS S3 — the files\n")
        self.area.commit(self.shop, "Files in S3")
        self.assertIn("lists AWS S3 under `## Uses`, which the team writes Amazon S3: write it Amazon S3", self.index().stdout)
        self.settle()
        self.assertIn("- Amazon S3 — the files", (self.shop / "docs" / "wiki.md").read_text(encoding="utf-8"))

class FourthReview(Reviewed):
    """Each case here is one a fourth outside review found open. Each failure is followed by what a person
    does next, and both leave the repos as they should be: nothing written outside, nothing lost, nothing
    committed that the check did not read."""

    def settle(self, **env: str):
        return self.area.miki("settle", str(self.shop), **{"MIKI_JUDGE": str(self.judge), "HOME": str(self.home), **env})

    def change_alpha(self) -> None:
        (self.alpha / "docs" / "notes" / "more.md").write_text("# More\n\nM-5 is one more fact.\n", encoding="utf-8")
        self.area.commit(self.alpha, "One more note")

    def test_raw_as_a_link_to_another_repo_is_never_emptied(self):
        self.area.start()
        other = self.repo("other", {"alpha/keep.md": "Keep me.\n"})
        shutil.rmtree(self.main / "raw")
        (self.main / "raw").symlink_to(other)
        self.change_alpha()
        self.assertNotEqual(self.area.miki("sync", str(self.main)).returncode, 0)
        self.assertEqual((other / "alpha" / "keep.md").read_text(encoding="utf-8"), "Keep me.\n")

    def test_docs_as_a_link_to_another_repo_is_never_written(self):
        other = self.repo("other", {"README.md": "# other\n"})
        gamma = self.repo("gamma", {"README.md": "# gamma\n"})
        (gamma / "docs").symlink_to(other)
        self.area.miki("index", str(gamma))
        self.assertEqual(sorted(p.name for p in other.iterdir()), [".git", "README.md"])

    def test_a_repo_inside_a_copy_is_never_removed(self):
        self.area.start()
        self.ingest()
        nested = self.repo("wiki/raw/alpha/experiment", {"notes.md": "Mine.\n"})
        self.change_alpha()
        self.area.miki("sync", str(self.main))  # the copy is renewed around it, file by file
        self.assertEqual((nested / "notes.md").read_text(encoding="utf-8"), "Mine.\n")
        self.assertEqual(self.area.git(nested, "log", "--format=%s").strip(), "Start")

    def test_new_makes_nothing_inside_the_wiki(self):
        self.area.start()
        target = self.main / "raw" / "alpha" / "experiment"
        self.assertNotEqual(self.area.miki("new", str(self.main), str(target), "plain", "").returncode, 0)
        self.assertFalse(target.exists())

    def test_an_ignored_file_the_agent_overwrote_is_put_back(self):
        self.connect(self.area.root / "team-wiki")
        (self.shop / ".gitignore").write_text(".env\n", encoding="utf-8")
        self.area.commit(self.shop, "Connect")
        (self.shop / ".env").write_text("KEY=mine\n", encoding="utf-8")
        self.assertEqual(self.settle(FAKE_STRAY=".env").returncode, 1)
        self.assertEqual((self.shop / ".env").read_text(encoding="utf-8"), "KEY=mine\n")
        self.assertEqual(self.settle().returncode, 0)  # the retry asks again and commits
        self.assertEqual((self.shop / ".env").read_text(encoding="utf-8"), "KEY=mine\n")

    def test_a_log_entry_a_person_has_not_committed_starts_no_agent(self):
        self.connect(self.area.root / "team-wiki")
        self.area.commit(self.shop, "Connect")
        log = self.shop / "docs" / "log.md"
        log.write_text("# Log\n\n- A line of mine.\n", encoding="utf-8")
        done = self.settle()
        self.assertEqual(done.returncode, 1)
        self.assertIn("docs/log.md has changes not committed, so no agent was started", done.stdout)
        self.assertEqual(self.area.calls(), [])
        self.assertEqual(log.read_text(encoding="utf-8"), "# Log\n\n- A line of mine.\n")
        self.area.commit(self.shop, "My line")
        self.assertEqual(self.settle().returncode, 0)
        self.assertIn("A line of mine.", self.area.git(self.shop, "show", "HEAD:docs/log.md"))

    def test_a_project_with_its_own_miki_json_still_has_its_wiki_watched(self):
        wiki = self.area.root / "team-wiki"
        self.connect(wiki)
        (self.shop / "miki.json").write_text("{}\n", encoding="utf-8")
        self.area.commit(self.shop, "Connect")
        done = self.settle(FAKE_STRAY=str(wiki / "evidence.md"))
        self.assertEqual(done.returncode, 1)
        self.assertIn(f"{wiki / 'evidence.md'} changed while the agent ran", done.stdout)  # said, and left as it is: it may be a person's
        self.assertEqual(self.area.git(wiki, "status", "--porcelain"), "?? evidence.md\n?? flags.jsonl\n")

    def test_a_refused_settle_is_not_taken_as_settled_on_the_retry(self):
        wiki = self.area.root / "team-wiki"
        self.connect(wiki)
        self.area.commit(self.shop, "Connect")
        before = self.area.head(self.shop)
        hook = self.shop / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        self.assertNotEqual(self.settle().returncode, 0)
        self.assertEqual(self.area.git(self.shop, "diff", "--cached", "--name-only"), "")
        self.assertEqual(self.area.git(self.shop, "status", "--porcelain"), "")  # nothing written for the retry to take as done
        self.assertEqual(self.area.head(self.shop), before)
        flags = (wiki / "flags.jsonl").read_text(encoding="utf-8") if (wiki / "flags.jsonl").is_file() else ""
        self.assertNotIn('"settled"', flags)
        hook.unlink()
        self.assertEqual(self.settle().returncode, 0)  # asked again, and committed
        self.assertIn("- Slack", self.area.git(self.shop, "show", "HEAD:docs/wiki.md"))
        self.assertEqual(self.area.git(self.shop, "status", "--porcelain"), "")
        self.assertIn('"settled"', (wiki / "flags.jsonl").read_text(encoding="utf-8"))

    def test_a_failed_repair_leaves_nothing_for_the_next_ingest_to_refuse(self):
        self.area.start()
        self.ingest()
        self.change_alpha()
        self.ingest(1, FAKE_MISTAKE="1", FAKE_FAIL_REPAIR="1")
        self.assertEqual(self.area.git(self.main, "status", "--porcelain", "--", "wiki", "AGENTS.md", "miki.json"), "")
        self.ingest()
        self.assertIn("M-5", self.area.git(self.main, "show", "HEAD:wiki/alpha.md"))

    def test_a_refused_ingest_commit_leaves_nothing_for_the_next_ingest_to_refuse(self):
        self.area.start()
        hook = self.main / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        self.assertNotEqual(self.area.miki("ingest", str(self.main)).returncode, 0)
        self.assertEqual(self.area.git(self.main, "status", "--porcelain", "--", "wiki", "AGENTS.md", "miki.json"), "")
        hook.unlink()
        self.ingest()
        self.assertIn("F-1", self.area.git(self.main, "show", "HEAD:wiki/alpha.md"))

    def test_a_committed_list_of_pages_shows_only_what_is_committed(self):
        self.connect(self.area.root / "team-wiki")
        (self.shop / "docs" / "notes").mkdir()
        (self.shop / "docs" / "notes" / "plan.md").write_text("# Plan\n", encoding="utf-8")
        self.area.commit(self.shop, "Connect")
        (self.shop / "docs" / "notes" / "plan.md").write_text("# Secret plan\n", encoding="utf-8")
        (self.shop / "docs" / "notes" / "private.md").write_text("# Private\n", encoding="utf-8")
        self.area.git(self.shop, "add", "docs/notes/private.md")
        self.assertEqual(self.settle().returncode, 0)
        committed = self.area.git(self.shop, "show", "HEAD:docs/wiki.md")
        self.assertIn("[Plan](notes/plan.md)", committed)
        self.assertNotIn("Secret", committed)
        self.assertNotIn("private", committed)
        self.assertEqual(self.area.git(self.shop, "diff", "--cached", "--name-only").strip(), "docs/notes/private.md")

    def test_an_answer_inside_the_list_of_pages_is_not_committed(self):
        self.connect(self.area.root / "team-wiki")
        self.index()
        self.area.commit(self.shop, "Connect")
        before = self.area.head(self.shop)
        self.assertEqual(self.settle(FAKE_IN_PAGES="1").returncode, 1)
        self.assertEqual(self.area.head(self.shop), before)

    def test_a_linked_decisions_folder_counts_for_nothing(self):
        self.say("- Twilio — texts\n")
        outside = self.area.root / "decisions"
        shutil.move(str(self.shop / "docs" / "adr"), str(outside))
        (outside / "002-texts.md").write_text("# 2. Texts\n\n## Status\n\naccepted\n\nTwilio sends them.\n", encoding="utf-8")
        (self.shop / "docs" / "adr").symlink_to(outside)
        self.assertIn("lists Twilio under `## Uses`, and no decision in docs/adr/ names it", self.index().stdout)

    def test_a_page_git_is_told_not_to_watch_is_never_published(self):
        self.area.start()
        remote = self.area.root / "wiki-remote.git"
        self.area.git(self.area.root, "init", "-q", "--bare", str(remote))
        self.area.git(self.main, "remote", "add", "origin", str(remote))
        self.ingest()
        self.area.git(self.main, "push", "-q", "-u", "origin", "main")
        there = self.area.git(remote, "rev-parse", "main").strip()
        page = self.main / "wiki" / "alpha.md"
        self.area.git(self.main, "update-index", "--assume-unchanged", "wiki/alpha.md")
        page.write_text(page.read_text(encoding="utf-8") + "\nA hand edit git does not see.\n", encoding="utf-8")
        self.change_alpha()
        self.ingest(1)
        self.assertEqual(self.area.git(remote, "rev-parse", "main").strip(), there)

    def test_a_page_named_like_a_project_finding_is_still_repaired(self):
        self.area.start()
        self.ingest()
        page = self.main / "wiki" / "what policy rules out.md"
        page.write_text("# Policy\n\n- The amount is in dollars, F-888. (raw/alpha/docs/notes/orders.md)\n", encoding="utf-8")
        self.area.commit(self.main, "A page with an odd name")
        self.ingest()
        self.assertTrue([call for call in self.area.calls() if call.startswith("Repair.") and "what policy rules out.md" in call])
        self.assertNotIn("F-888", self.area.wiki_text())

    def test_a_project_git_cannot_read_has_its_copy_put_back_as_committed(self):
        self.area.start()
        self.ingest()
        shutil.move(str(self.alpha), str(self.area.root / "moved"))
        copy = self.main / "raw" / "alpha" / "docs" / "notes" / "orders.md"
        copy.write_text(copy.read_text(encoding="utf-8") + "\nF-9: a hand edit of the copy.\n", encoding="utf-8")
        self.area.miki("ingest", str(self.main))
        self.assertNotIn("F-9", self.area.git(self.main, "show", "HEAD:raw/alpha/docs/notes/orders.md"))

    def test_a_change_of_someone_s_to_miki_json_is_never_committed_by_add(self):
        self.area.start()
        config = self.main / "miki.json"
        config.write_text(config.read_text(encoding="utf-8").replace('"projects"', '"note": "mine",\n  "projects"', 1), encoding="utf-8")
        before = self.area.head(self.main)
        gamma = self.repo("gamma", {"README.md": "# gamma\n"})
        self.assertNotEqual(self.area.miki("add", str(self.main), str(gamma)).returncode, 0)
        self.assertEqual(self.area.head(self.main), before)
        self.assertIn('"note": "mine"', config.read_text(encoding="utf-8"))

    def test_new_again_changes_nothing(self):
        self.area.start()
        target = self.area.root / "empty"
        ask = ("new", str(self.main), str(target), "plain", "Nothing yet.")
        self.assertEqual(self.area.miki(*ask).returncode, 0)
        (target / "mine.txt").write_text("Mine.\n", encoding="utf-8")
        seen = [self.area.git(repo, "rev-parse", "HEAD") + self.area.git(repo, "status", "--porcelain") for repo in (self.main, target)]
        calls = self.area.calls()
        again = self.area.miki(*ask)
        self.assertEqual(again.returncode, 0, again.stdout)
        self.assertIn("Nothing was changed", again.stdout)
        self.assertEqual(seen, [self.area.git(repo, "rev-parse", "HEAD") + self.area.git(repo, "status", "--porcelain") for repo in (self.main, target)])
        self.assertEqual(self.area.calls(), calls)

    def test_new_finishes_a_run_that_was_cut_short(self):
        self.area.start()
        target = self.area.root / "empty"
        ask = ("new", str(self.main), str(target), "plain", "Nothing yet.")
        self.area.miki(*ask)
        self.area.git(target, "rm", "-q", "docs/status.md")
        self.area.git(target, "commit", "-qm", "As if it had stopped here")
        self.assertEqual(self.area.miki(*ask).returncode, 0)
        self.assertIn("# Status", self.area.git(target, "show", "HEAD:docs/status.md"))
        self.assertIn("Nothing was changed", self.area.miki(*ask).stdout)

    def test_new_and_index_agree(self):
        self.area.start()
        template = self.main / "templates" / "noisy"
        (template / "docs").mkdir(parents=True)
        (template / "post.py").write_text("import slack_sdk\n", encoding="utf-8")
        (template / "docs" / "wiki.md").write_text("# {{name}}\n\n## Uses\n", encoding="utf-8")
        self.area.commit(self.main, "A template")
        target = self.area.root / "noisy-one"
        made = self.area.miki("new", str(self.main), str(target), "noisy", "")
        index = self.area.miki("index", str(target))
        self.assertEqual(made.returncode == 0, index.returncode == 0, made.stdout + index.stdout)

    def test_a_description_with_no_uses_fails_again_on_the_retry(self):
        self.area.start()
        gamma = self.repo("gamma", {"README.md": "# gamma\n"})
        self.assertEqual(self.area.miki("add", str(self.main), str(gamma), FAKE_NO_USES="1").returncode, 1)
        self.assertEqual(self.area.git(gamma, "status", "--porcelain"), "")  # nothing left for the retry to take
        self.assertEqual(self.area.miki("add", str(self.main), str(gamma)).returncode, 0)  # asked again
        self.assertIn("## Uses", self.area.git(gamma, "show", "HEAD:docs/wiki.md"))

    def test_a_line_that_was_longer_when_committed_is_not_kept_as_read(self):
        wiki = self.area.root / "team-wiki"
        self.connect(wiki)
        (self.shop / "app.py").write_text("import slack_sdk_extra\n", encoding="utf-8")
        self.area.commit(self.shop, "Connect")
        (self.shop / "app.py").write_text("import slack_sdk\n", encoding="utf-8")
        self.index(MIKI_JUDGE="")
        flags = [json.loads(line) for line in (wiki / "flags.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([line for flag in flags for line in flag.get("lines", []) if "text" in line], [])

    def test_certain_use_under_not_used_needs_its_own_name_and_its_own_file(self):
        (self.shop / "post.py").write_text("import slack_sdk\n", encoding="utf-8")
        home = self.shop / "docs" / "wiki.md"
        for entry in ("- Slack Archive — sample only in post.py\n", "- Slack — sample only in post.py~\n"):
            home.write_text("# shop\n\n## Uses\n\n- Snowflake — the orders\n\n## Not used\n\n" + entry, encoding="utf-8")
            self.assertIn("Slack", self.index(MIKI_JUDGE="").stdout, entry)
            self.assertNotEqual(self.index(MIKI_JUDGE="").returncode, 0, entry)

    def test_a_team_rule_holds_however_the_name_is_written(self):
        team = self.area.root / "team"
        (team / "docs" / "adr").mkdir(parents=True)
        (team / "docs" / "adr" / "001-files.md").write_text("# 1. Files\n\n## Status\n\naccepted\n\nNot: Amazon S3\n", encoding="utf-8")
        self.area.git(team, "init", "-q", "-b", "main")
        self.area.commit(team, "Start")
        (self.alpha / "docs" / "wiki.md").write_text("# alpha\n\nAn orders app.\n\n## Uses\n\n- Amazon-S3 — files\n", encoding="utf-8")
        self.area.commit(self.alpha, "Add the pointer")
        self.area.start()
        self.area.miki("sync", str(self.main))
        self.assertIn("raw/alpha/docs/wiki.md uses Amazon S3, which team/ADR-001 rules out", self.area.miki("check", str(self.main)).stdout)

    def test_a_number_a_source_does_not_state_is_found_however_it_is_cited(self):
        self.area.start()
        notes = self.alpha / "docs" / "notes"
        (notes / "10.md").write_text("# Cost\n\nThe cost is 5 cents.\n", encoding="utf-8")
        (notes / "old screens.md").write_text("# Screens\n\nF-11 is the old screen.\n", encoding="utf-8")
        (notes / "old orders.md").write_text("# Orders\n\nF-22 is the old order.\n", encoding="utf-8")
        self.area.commit(self.alpha, "Three notes")
        self.ingest()
        page = self.main / "wiki" / "alpha.md"
        kept = page.read_text(encoding="utf-8")
        for wrong, shown in (("The cost is 10 cents. (raw/alpha/docs/notes/10.md)", "`10`"),
                             ("The cost is -5 cents. (raw/alpha/docs/notes/10.md)", "`-5`"),
                             ("F-22 is the old screen. (raw/alpha/docs/notes/old screens.md)", "`F-22`")):  # fmt: skip
            page.write_text(kept + "\n- " + wrong + "\n", encoding="utf-8")
            self.assertIn(shown, self.area.miki("check", str(self.main)).stdout, wrong)

    def test_a_fact_from_a_text_file_stays_owed(self):
        self.area.start()
        (self.alpha / "docs" / "spec.txt").write_text("F-7 is the spec's id.\n", encoding="utf-8")
        self.area.commit(self.alpha, "A spec")
        self.ingest()
        page = self.main / "wiki" / "alpha.md"
        page.write_text("".join(line for line in page.read_text(encoding="utf-8").splitlines(True) if "F-7" not in line), encoding="utf-8")
        self.area.commit(self.main, "A bad edit")
        self.assertIn("which the wiki stated before and does not now", self.area.miki("check", str(self.main)).stdout)

    def test_a_folder_that_is_not_a_repo_gets_no_flags(self):
        fake = self.area.root / "fake-wiki"
        fake.mkdir()
        (fake / "miki.json").write_text(json.dumps({"projects": {"shop": os.path.relpath(self.shop, fake)}, "ingested": {}}), encoding="utf-8")
        back = os.path.relpath(fake / "wiki" / "index.md", self.shop)
        (self.shop / "AGENTS.md").write_text(f"<!-- miki:start -->\nThe team wiki is at `{back}`.\n<!-- miki:end -->\n", encoding="utf-8")
        (self.shop / "post.py").write_text("import slack_sdk\n", encoding="utf-8")
        self.index(MIKI_JUDGE="")
        self.assertFalse((fake / "flags.jsonl").exists())

    def test_a_project_whose_repo_is_gone_is_not_read_from_the_repo_around_it(self):
        outer = self.repo("outer", {"README.md": "# outer\n", "docs/wiki.md": "# outer\n\nO-1 is the outer repo's.\n\n## Uses\n"})
        gamma = self.repo("outer/gamma", {"README.md": "# gamma\n", "docs/wiki.md": "# gamma\n\n## Uses\n"})
        self.area.start()
        self.assertEqual(self.area.miki("add", str(self.main), str(gamma)).returncode, 0)
        self.area.miki("sync", str(self.main))
        shutil.rmtree(gamma / ".git")
        (gamma / "docs" / "notes").mkdir()
        (gamma / "docs" / "notes" / "outer.md").write_text("# Outer\n\nO-2 is the outer repo's.\n", encoding="utf-8")
        self.area.commit(outer, "Take gamma in")
        done = self.area.miki("sync", str(self.main))
        self.assertIn("gamma: git cannot read a commit", done.stdout)
        self.assertFalse((self.main / "raw" / "gamma" / "docs" / "notes" / "outer.md").exists())
        self.assertEqual(self.area.git(outer, "log", "-1", "--format=%s").strip(), "Take gamma in")

    def test_an_object_git_does_not_have_stops_one_project_only(self):
        self.area.start()
        blob = self.area.git(self.alpha, "rev-parse", "HEAD:docs/notes/orders.md").strip()
        (self.alpha / ".git" / "objects" / blob[:2] / blob[2:]).unlink()
        (self.area.root / "beta" / "docs" / "notes" / "more.md").write_text("# More\n\nB-2 is new.\n", encoding="utf-8")
        self.area.commit(self.area.root / "beta", "More")
        done = self.area.miki("sync", str(self.main))
        self.assertNotIn("Traceback", done.stderr)
        self.assertTrue((self.main / "raw" / "beta" / "docs" / "notes" / "more.md").is_file())

    def test_a_name_with_a_question_mark_still_leads_to_its_page(self):
        gamma = self.repo("gamma", {"README.md": "# gamma\n", "docs/what?now.md": "# What now\n"})
        self.assertNotIn("which is not there", self.area.miki("index", str(gamma)).stdout)

    def test_a_settle_that_writes_only_a_decision_commits_the_list_that_names_it(self):
        self.connect(self.area.root / "team-wiki")
        self.say("- Twilio — texts\n")
        self.area.commit(self.shop, "Connect")
        self.assertEqual(self.settle(MIKI_JUDGE="").returncode, 0)
        self.assertEqual(self.area.git(self.shop, "status", "--porcelain"), "")
        self.assertIn("adr/002-what-the-stand-in-chose.md", self.area.git(self.shop, "show", "HEAD:docs/wiki.md"))


class FifthReview(Reviewed):
    """Each case here is one a fifth outside review found open. Agents and checks now work in miki's own
    checkout of a repo, so each case checks that the person's folder is as they left it after a failure,
    and that the retry does the work again."""

    def settle(self, **env: str):
        return self.area.miki("settle", str(self.shop), **{"MIKI_JUDGE": str(self.judge), "HOME": str(self.home), **env})

    def change_alpha(self, name: str = "more.md", text: str = "# More\n\nM-5 is one more fact.\n") -> None:
        (self.alpha / "docs" / "notes" / name).write_text(text, encoding="utf-8")
        self.area.commit(self.alpha, "One more note")

    def ignore_in_wiki(self, *patterns: str) -> None:
        (self.main / ".gitignore").write_text("".join(f"{p}\n" for p in patterns), encoding="utf-8")
        self.area.commit(self.main, "Ignore")

    def test_a_repo_inside_a_copy_is_kept_when_its_project_is_gone(self):
        self.area.start()
        self.ingest()
        nested = self.repo("wiki/raw/alpha/experiment", {"notes.md": "Mine.\n"})
        shutil.move(str(self.alpha), str(self.area.root / "moved"))
        self.area.miki("sync", str(self.main))
        self.area.miki("ingest", str(self.main))
        self.assertEqual((nested / "notes.md").read_text(encoding="utf-8"), "Mine.\n")
        self.assertEqual(self.area.git(nested, "log", "--format=%s").strip(), "Start")

    def test_a_failed_repair_leaves_a_person_s_ignored_page_alone(self):
        self.area.start()
        self.ignore_in_wiki("wiki/private-draft.md")
        self.ingest()
        draft = self.main / "wiki" / "private-draft.md"
        draft.write_text("# Mine\n", encoding="utf-8")
        self.change_alpha()
        self.ingest(1, FAKE_MISTAKE="1", FAKE_FAIL_REPAIR="1")
        self.assertEqual(draft.read_text(encoding="utf-8"), "# Mine\n")
        self.ingest()  # the retry does it all again
        self.assertIn("M-5", self.area.git(self.main, "show", "HEAD:wiki/alpha.md"))

    def test_a_large_change_of_a_person_s_own_is_never_overwritten(self):
        self.connect(self.area.root / "team-wiki")
        big = self.shop / "big.txt"
        big.write_text("x" * (1 << 21), encoding="utf-8")
        self.area.commit(self.shop, "Connect")
        big.write_text("mine " * (1 << 19), encoding="utf-8")
        self.assertEqual(self.settle(FAKE_STRAY="big.txt").returncode, 1)
        self.assertEqual(big.read_text(encoding="utf-8"), "mine " * (1 << 19))

    def test_a_file_a_person_makes_while_the_agent_runs_is_theirs(self):
        self.connect(self.area.root / "team-wiki")
        self.area.commit(self.shop, "Connect")
        made = self.shop / "new.py"
        self.assertEqual(self.settle(FAKE_STRAY=str(made)).returncode, 0)  # the stand-in plays the person here
        self.assertTrue(made.is_file())
        self.assertIn("- Slack", self.area.git(self.shop, "show", "HEAD:docs/wiki.md"))

    def test_a_file_the_wiki_ignores_in_raw_docs_is_never_committed(self):
        self.area.start()
        self.ignore_in_wiki(".env")
        (self.main / "raw" / "docs" / ".env").write_text("KEY=private\n", encoding="utf-8")
        (self.main / "raw" / "docs" / "team.md").write_text("# Team\n\nT-1 is the team's.\n", encoding="utf-8")
        self.area.miki("ingest", str(self.main))
        held = self.area.git(self.main, "ls-tree", "-r", "--name-only", "HEAD", "raw/docs").split()
        self.assertIn("raw/docs/team.md", held)
        self.assertNotIn("raw/docs/.env", held)

    def test_index_outside_git_never_writes_through_a_linked_docs(self):
        outside = self.area.root / "outside"
        outside.mkdir()
        loose = self.area.root / "loose"
        loose.mkdir()
        (loose / "docs").symlink_to(outside)
        self.area.miki("index", str(loose))
        self.assertEqual(list(outside.iterdir()), [])

    def test_the_check_reads_the_code_as_committed(self):
        self.connect(self.area.root / "team-wiki")
        (self.shop / "post.py").write_text("import slack_sdk\n", encoding="utf-8")
        self.area.commit(self.shop, "Connect")
        (self.shop / "post.py").unlink()  # a change not committed: the commit still uses Slack
        (self.shop / "docs" / "notes").mkdir()
        (self.shop / "docs" / "notes" / "draft.md").write_text("# Draft\n", encoding="utf-8")
        self.assertEqual(self.settle(MIKI_JUDGE="").returncode, 0)
        committed = self.area.git(self.shop, "show", "HEAD:docs/wiki.md")
        self.assertIn("- Slack", committed)
        self.assertNotIn("draft", committed)
        self.assertFalse((self.shop / "post.py").exists())  # and the person's change is still theirs

    def test_a_page_the_wiki_ignores_never_lets_a_wrong_wiki_out(self):
        self.area.start()
        self.ignore_in_wiki("wiki/local.md")
        remote = self.area.root / "wiki-remote.git"
        self.area.git(self.area.root, "init", "-q", "--bare", str(remote))
        self.area.git(self.main, "remote", "add", "origin", str(remote))
        self.ingest()
        self.area.git(self.main, "push", "-q", "-u", "origin", "main")
        there = self.area.git(remote, "rev-parse", "main").strip()
        self.change_alpha("extra.md", "# Extra\n\nX-3 is an extra fact.\n")
        (self.main / "wiki" / "local.md").write_text("# Local\n\n- X-3 is an extra fact. (raw/alpha/docs/notes/extra.md)\n", encoding="utf-8")
        self.ingest(1, MIKI_AGENT="true")  # an agent that writes nothing: only the ignored page cites the note
        self.assertEqual(self.area.git(remote, "rev-parse", "main").strip(), there)

    def test_a_hand_edit_of_a_copy_never_reaches_a_commit(self):
        self.area.start()
        self.ingest()
        agents = self.alpha / "AGENTS.md"
        agents.write_text(agents.read_text(encoding="utf-8").replace("The team wiki is at", "The old wiki was at"), encoding="utf-8")
        self.area.commit(self.alpha, "Lead elsewhere")
        copy = self.main / "raw" / "alpha" / "docs" / "notes" / "orders.md"
        copy.write_text(copy.read_text(encoding="utf-8") + "\nF-9: a hand edit of the copy.\n", encoding="utf-8")
        (self.main / "raw" / "docs" / "team.md").write_text("# Team\n\nT-1 is the team's.\n", encoding="utf-8")
        self.area.miki("ingest", str(self.main))
        self.assertNotIn("F-9", self.area.git(self.main, "show", "HEAD:raw/alpha/docs/notes/orders.md"))

    def test_a_refused_description_is_asked_again_on_the_retry(self):
        self.area.start()
        gamma = self.repo("gamma", {"README.md": "# gamma\n"})
        hook = gamma / ".git" / "hooks" / "commit-msg"
        hook.write_text("#!/bin/sh\ngrep -q 'Say what' \"$1\" && exit 1\nexit 0\n", encoding="utf-8")
        hook.chmod(0o755)
        self.assertNotEqual(self.area.miki("add", str(self.main), str(gamma)).returncode, 0)
        self.assertNotIn("## Uses", self.area.git(gamma, "show", "HEAD:docs/wiki.md"))
        hook.unlink()
        self.assertEqual(self.area.miki("add", str(self.main), str(gamma)).returncode, 0)
        self.assertIn("## Uses", self.area.git(gamma, "show", "HEAD:docs/wiki.md"))
        self.assertEqual(self.area.git(gamma, "status", "--porcelain"), "")

    def test_a_description_with_a_broken_link_is_not_committed(self):
        self.area.start()
        gamma = self.repo("gamma", {"README.md": "# gamma\n"})
        self.assertEqual(self.area.miki("add", str(self.main), str(gamma), FAKE_BROKEN_LINK="1").returncode, 1)
        self.assertNotIn("gone.md", self.area.git(gamma, "show", "HEAD:docs/wiki.md"))

    def test_a_dropped_fact_written_with_a_true_minus_stays_owed(self):
        self.area.start()
        self.change_alpha("fee.md", "# Fee\n\nThe fee is \u22125 cents.\n")
        self.ingest()
        page = self.main / "wiki" / "alpha.md"
        page.write_text("".join("- The fee is in cents. (raw/alpha/docs/notes/fee.md)\n" if "fee" in line else line
                                for line in page.read_text(encoding="utf-8").splitlines(True)), encoding="utf-8")
        self.area.commit(self.main, "A bad edit")
        self.ingest(1, MIKI_AGENT="true")
        self.assertIn("`-5`, which the wiki stated before and does not now", self.ingest(1, MIKI_AGENT="true").stdout)  # still owed on the retry

    def test_a_number_is_a_whole_number(self):
        self.area.start()
        self.change_alpha("fee.md", "# Fee\n\nThe fee is $5.75, for 1,200 orders.\n")
        self.ingest()
        page = self.main / "wiki" / "alpha.md"
        kept = page.read_text(encoding="utf-8")
        for wrong, shown in (("The fee is 5. (raw/alpha/docs/notes/fee.md)", "`5`"), ("It is for 200 orders. (raw/alpha/docs/notes/fee.md)", "`200`")):
            page.write_text(kept + "\n- " + wrong + "\n", encoding="utf-8")
            self.assertIn(shown, self.area.miki("check", str(self.main)).stdout, wrong)
        page.write_text(kept + "\n- The fee is $5.75, for 1,200 orders. (raw/alpha/docs/notes/fee.md)\n", encoding="utf-8")
        self.assertNotIn("fee.md`", self.area.miki("check", str(self.main)).stdout)

    def test_an_ingest_that_fails_or_writes_what_is_not_text_leaves_nothing_behind(self):
        self.area.start()
        self.ingest()
        self.change_alpha()
        self.ingest(1, MIKI_AGENT="false")
        self.assertEqual(self.area.git(self.main, "status", "--porcelain"), "")
        done = self.area.miki("ingest", str(self.main), MIKI_AGENT="sh -c 'printf \"\\377\" > wiki/index.md'")
        self.assertNotIn("Traceback", done.stderr)
        self.assertEqual(self.area.git(self.main, "status", "--porcelain"), "")

    def test_a_staged_home_page_is_a_person_s_change(self):
        self.connect(self.area.root / "team-wiki")
        self.area.commit(self.shop, "Connect")
        home = self.shop / "docs" / "wiki.md"
        home.write_text(home.read_text(encoding="utf-8") + "- Twilio — staged\n", encoding="utf-8")
        self.area.git(self.shop, "add", "docs/wiki.md")
        self.area.git(self.shop, "checkout", "--", "docs/wiki.md")
        self.index()  # the working copy now differs only in miki's list of pages
        self.assertEqual(self.settle().returncode, 1)
        self.assertEqual(self.area.calls(), [])
        self.assertIn("Twilio", self.area.git(self.shop, "show", ":docs/wiki.md"))

    def test_a_log_a_person_deleted_is_not_made_again(self):
        self.area.start()
        (self.alpha / "docs" / "log.md").unlink()
        self.area.miki("add", str(self.main), str(self.alpha))
        self.assertFalse((self.alpha / "docs" / "log.md").exists())

    def test_a_citation_names_a_file_whole_and_a_file_name_states_nothing(self):
        self.area.start()
        self.change_alpha("old screens.md", "# Screens\n\nS-4 is the old screen.\n")
        self.change_alpha("G-7.md", "# Seventh\n\nG-7 is the seventh fact.\n")
        self.ingest()
        page = self.main / "wiki" / "alpha.md"
        kept = page.read_text(encoding="utf-8")
        page.write_text(kept + "\n- S-4 is the old screen. (raw/alpha/docs/notes/old screens.md.bak)\n", encoding="utf-8")
        self.assertIn("cites raw/alpha/docs/notes/old, which is gone", self.area.miki("check", str(self.main)).stdout)
        page.write_text("".join(line for line in kept.splitlines(True) if "G-7 is" not in line)
                        + "\n- The seventh fact. (raw/alpha/docs/notes/G-7.md)\n", encoding="utf-8")
        self.assertIn("`G-7`, which the wiki stated before and does not now", self.area.miki("check", str(self.main)).stdout)

    def test_a_note_named_like_a_project_finding_is_still_wrong(self):
        self.area.start()
        self.ingest()
        self.change_alpha("what policy rules out.md", "# Policy\n\nP-1 is the policy.\n")
        done = self.ingest(1, MIKI_AGENT="true")
        self.assertIn("is a note, which no wiki page cites", done.stdout)

    def test_one_name_for_a_team_rule_and_for_a_topic(self):
        team = self.area.root / "team"
        (team / "docs" / "adr").mkdir(parents=True)
        (team / "docs" / "adr" / "001-files.md").write_text("# 1. Files\n\n## Status\n\naccepted\n\nNot: Amazon S3\n", encoding="utf-8")
        self.area.git(team, "init", "-q", "-b", "main")
        self.area.commit(team, "Start")
        for project in (self.alpha, self.area.root / "beta"):
            (project / "docs" / "wiki.md").write_text(f"# {project.name}\n\n## Uses\n\n- AmazonS3 — files\n", encoding="utf-8")
            self.area.commit(project, "Files")
        self.area.start()
        self.area.miki("sync", str(self.main))
        (self.main / "wiki" / "amazon-s3.md").write_text("# Amazon-S3\n\nBoth keep files there. (raw/alpha/docs/wiki.md) (raw/beta/docs/wiki.md)\n", encoding="utf-8")
        found = self.area.miki("check", str(self.main)).stdout
        self.assertIn("raw/alpha/docs/wiki.md uses Amazon S3, which team/ADR-001 rules out", found)
        self.assertNotIn("which no topic page", found)

    def test_a_settle_may_not_change_the_template_or_reuse_a_number(self):
        self.connect(self.area.root / "team-wiki")
        self.area.commit(self.shop, "Connect")
        before = self.area.head(self.shop)
        for stray in ("docs/adr/000-template.md", "docs/adr/001-again.md"):
            self.assertEqual(self.settle(FAKE_STRAY=stray).returncode, 1, stray)
            self.assertEqual(self.area.head(self.shop), before, stray)
            self.area.git(self.shop, "checkout", "--", ".")
            self.area.git(self.shop, "clean", "-fdq")

    def test_a_template_that_links_out_or_makes_git_is_refused(self):
        self.area.start()
        secret = self.area.root / "secret.md"
        secret.write_text("Not for a template.\n", encoding="utf-8")
        for name, make in (("linked", lambda t: (t / "notes.md").symlink_to(secret)),
                           ("gitty", lambda t: (t / "dot-git").mkdir() or (t / "dot-git" / "config").write_text("[core]\n", encoding="utf-8"))):
            template = self.main / "templates" / name
            template.mkdir(parents=True)
            make(template)
            target = self.area.root / f"{name}-one"
            self.assertNotEqual(self.area.miki("new", str(self.main), str(target), name, "").returncode, 0, name)
            self.assertFalse(target.exists(), name)

    def test_what_follows_a_marker_on_its_line_is_kept(self):
        self.area.start()
        agents = self.alpha / "AGENTS.md"
        agents.write_text(agents.read_text(encoding="utf-8").rstrip("\n") + "Keep this sentence.\n", encoding="utf-8")
        home = self.alpha / "docs" / "wiki.md"
        home.write_text(home.read_text(encoding="utf-8").rstrip("\n") + "Keep this too.\n", encoding="utf-8")
        self.area.commit(self.alpha, "Text right after the markers")
        self.area.miki("add", str(self.main), str(self.alpha))
        self.area.miki("index", str(self.alpha))
        self.assertIn("Keep this sentence.", agents.read_text(encoding="utf-8"))
        self.assertIn("Keep this too.", home.read_text(encoding="utf-8"))


class SixthReview(Reviewed):
    """Cases a sixth outside review found open before its answer was cut off."""

    def settle(self, **env: str):
        return self.area.miki("settle", str(self.shop), **{"MIKI_JUDGE": str(self.judge), "HOME": str(self.home), **env})

    def test_only_the_record_is_committed_whatever_else_the_checkout_holds(self):
        self.connect(self.area.root / "team-wiki")
        self.area.commit(self.shop, "Connect")
        self.assertEqual(self.settle(FAKE_RUN="echo 'echo hi' > run.sh").returncode, 1)  # the agent writes a file it may not
        self.assertNotIn("run.sh", self.area.git(self.shop, "ls-tree", "-r", "--name-only", "HEAD"))
        self.assertFalse((self.shop / "run.sh").exists())

    def test_an_answer_handed_over_for_a_pull_request_has_its_log_line(self):
        wiki = self.area.root / "team-wiki"
        self.connect(wiki)
        data = json.loads((wiki / "miki.json").read_text(encoding="utf-8"))
        data["by_pull_request"] = ["shop"]
        (wiki / "miki.json").write_text(json.dumps(data), encoding="utf-8")
        self.area.commit(wiki, "By pull request")
        self.area.commit(self.shop, "Connect")
        remote = self.area.root / "shop-remote.git"
        self.area.git(self.area.root, "init", "-q", "--bare", str(remote))
        self.area.git(self.shop, "remote", "add", "origin", str(remote))
        self.area.git(self.shop, "push", "-q", "-u", "origin", "main")
        before = self.area.head(self.shop)
        self.assertEqual(self.settle().returncode, 0)
        self.assertEqual(self.area.head(self.shop), before)  # written, not committed
        self.assertIn("Settle what the check flagged", (self.shop / "docs" / "log.md").read_text(encoding="utf-8"))


class SeventhReview(Reviewed):
    """Each case here is one the sixth outside review found open once its answer came back whole: a change a
    person makes while an agent runs, a commit git or a hook would change, and checks a link or a spelling could pass."""

    def settle(self, where=None, **env: str):
        return self.area.miki("settle", str(where or self.shop), **{"MIKI_JUDGE": str(self.judge), "HOME": str(self.home), **env})

    def change_alpha(self, rel: str = "docs/notes/more.md", text: str = "# More\n\nM-5 is one more fact.\n") -> None:
        (self.alpha / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.alpha / rel).write_text(text, encoding="utf-8")
        self.area.commit(self.alpha, "One more note")

    def test_a_page_a_person_writes_in_the_wiki_while_its_agent_runs_is_kept(self):
        self.area.start()
        self.ingest()
        self.change_alpha()
        mine = self.main / "wiki" / "mine.md"
        done = self.ingest(1, FAKE_RUN=f"echo '# Mine' > '{mine}'")
        self.assertEqual(mine.read_text(encoding="utf-8"), "# Mine\n")
        self.assertIn("look at it", done.stdout)

    def test_a_file_the_wiki_ignores_is_never_written_over(self):
        self.area.start()
        (self.main / ".gitignore").write_text("raw/alpha/docs/notes/more.md\n", encoding="utf-8")
        self.area.commit(self.main, "Ignore")
        self.ingest()
        mine = self.main / "raw" / "alpha" / "docs" / "notes" / "more.md"
        mine.parent.mkdir(parents=True, exist_ok=True)
        mine.write_text("Mine.\n", encoding="utf-8")
        self.change_alpha()
        self.area.miki("ingest", str(self.main))
        self.assertEqual(mine.read_text(encoding="utf-8"), "Mine.\n")

    def test_add_never_writes_over_a_page_a_person_has_staged(self):
        self.area.start()
        gamma = self.repo("gamma", {"README.md": "# gamma\n"})
        (gamma / "docs").mkdir()
        (gamma / "docs" / "status.md").write_text("Mine.\n", encoding="utf-8")
        self.area.git(gamma, "add", "docs/status.md")
        (gamma / "docs" / "status.md").unlink()  # staged, and not in the folder
        self.area.miki("add", str(self.main), str(gamma))
        self.assertEqual(self.area.git(gamma, "show", ":docs/status.md"), "Mine.\n")

    def test_a_bare_repo_inside_a_copy_is_kept(self):
        self.area.start()
        self.ingest()
        bare = self.main / "raw" / "alpha" / "experiment.git"
        self.area.git(self.area.root, "init", "-q", "--bare", str(bare))
        self.change_alpha()
        self.area.miki("sync", str(self.main))
        self.assertEqual(self.area.git(bare, "rev-parse", "--is-bare-repository").strip(), "true")  # its empty folders too

    def test_a_copy_sync_wrote_and_did_not_commit_is_cleared_when_its_source_goes(self):
        self.area.start()
        self.change_alpha("docs/notes/brief.md", "# Brief\n\nB-1 is brief.\n")
        self.area.miki("sync", str(self.main))  # written, not committed: sync commits nothing
        self.area.git(self.alpha, "rm", "-q", "docs/notes/brief.md")
        self.area.commit(self.alpha, "Brief no more")
        self.area.miki("sync", str(self.main))
        self.assertFalse((self.main / "raw" / "alpha" / "docs" / "notes" / "brief.md").exists())

    def test_a_team_document_deleted_with_nothing_else_to_ingest_is_committed(self):
        self.area.start()
        team = self.main / "raw" / "docs" / "team.md"
        team.write_text("# Team\n\nT-1 is the team's.\n", encoding="utf-8")
        self.ingest()
        team.unlink()
        self.ingest()
        self.assertNotIn("raw/docs/team.md", self.area.git(self.main, "ls-tree", "-r", "--name-only", "HEAD"))
        self.assertEqual(self.area.git(self.main, "status", "--porcelain"), "")

    def test_a_commit_made_while_the_agent_runs_is_never_passed_over(self):
        self.connect(self.area.root / "team-wiki")
        self.area.commit(self.shop, "Connect")
        done = self.settle(FAKE_RUN=f"git -C '{self.shop}' -c user.name=t -c user.email=t@example.invalid commit -q --allow-empty -m Mine")
        self.assertEqual(done.returncode, 1)
        self.assertEqual(self.area.git(self.shop, "log", "-1", "--format=%s").strip(), "Mine")
        self.assertIn("Run this again", done.stdout)
        self.assertEqual(self.settle().returncode, 0)  # the retry does it all on the new commit
        self.assertIn("- Slack", self.area.git(self.shop, "show", "HEAD:docs/wiki.md"))

    def test_a_file_git_changes_on_its_way_into_the_commit_is_never_brought_over(self):
        self.connect(self.area.root / "team-wiki")
        (self.shop / ".gitattributes").write_text("docs/adr/002-* filter=loud\n", encoding="utf-8")
        self.area.commit(self.shop, "Connect")
        self.area.git(self.shop, "config", "filter.loud.clean", "sed s/stand-in/LOUD/")
        before = self.area.head(self.shop)
        self.assertEqual(self.settle().returncode, 1)
        self.assertEqual(self.area.head(self.shop), before)

    def test_a_hook_never_writes_what_the_check_reads(self):
        self.connect(self.area.root / "team-wiki")
        self.area.commit(self.shop, "Connect")
        hook = self.shop / ".git" / "hooks" / "post-checkout"
        hook.write_text("#!/bin/sh\necho 'Hooked.' >> docs/wiki.md\n", encoding="utf-8")  # runs in each new checkout
        hook.chmod(0o755)
        self.assertEqual(self.settle().returncode, 0)
        self.assertNotIn("Hooked", self.area.git(self.shop, "show", "HEAD:docs/wiki.md"))

    def test_a_home_page_left_changed_is_never_passed_as_committed(self):
        self.connect(self.area.root / "team-wiki")
        home = self.shop / "docs" / "wiki.md"
        home.write_text("# shop\n\nSells feed.\n", encoding="utf-8")
        self.area.commit(self.shop, "Connect")
        home.write_text("# shop\n\nSells feed.\n\n## Uses\n\n- Snowflake — the orders\n- Slack — alerts\n", encoding="utf-8")
        done = self.area.miki("add", str(self.area.root / "team-wiki"), str(self.shop), MIKI_JUDGE=str(self.judge), HOME=str(self.home))
        self.assertNotEqual(done.returncode, 0, done.stdout)
        self.assertIn("commit them", done.stdout)

    def test_an_answer_for_a_pull_request_is_handed_over_whatever_the_list_of_pages_says(self):
        self.by_pull_request()
        self.index()
        self.area.commit(self.shop, "List the pages")
        home = self.shop / "docs" / "wiki.md"
        text = home.read_text(encoding="utf-8")
        home.write_text(text.replace("<!-- miki:pages:end -->", "- an old line of the list\n<!-- miki:pages:end -->"), encoding="utf-8")
        self.assertEqual(self.settle().returncode, 0)
        self.assertIn("- Slack", home.read_text(encoding="utf-8"))

    def test_settle_runs_only_at_the_top_of_a_repo(self):
        sub = self.shop / "sub"
        (sub / "docs").mkdir(parents=True)
        (sub / "docs" / "wiki.md").write_text("# sub\n", encoding="utf-8")
        self.connect(self.area.root / "team-wiki")
        self.area.commit(self.shop, "Connect")
        before = self.area.head(self.shop)
        self.assertEqual(self.settle(sub).returncode, 2)
        self.assertEqual(self.area.head(self.shop), before)

    def test_a_change_to_the_block_not_committed_never_lifts_the_pull_request_rule(self):
        self.by_pull_request()
        agents = self.shop / "AGENTS.md"
        agents.write_text("Rules of my own.\n", encoding="utf-8")  # the block, and its link to the wiki, taken out and not committed
        before = self.area.head(self.shop)
        self.assertEqual(self.settle().returncode, 0)
        self.assertEqual(self.area.head(self.shop), before)

    def test_a_link_s_target_states_nothing_in_a_source(self):
        self.area.start()
        self.change_alpha("docs/notes/plan.md", "# Plan\n\nSee [the plan](plans/Q-42.md).\n")
        self.ingest()
        page = self.main / "wiki" / "alpha.md"
        page.write_text(page.read_text(encoding="utf-8") + "- Q-42 is the plan. (raw/alpha/docs/notes/plan.md)\n", encoding="utf-8")
        self.assertIn("states `Q-42`", self.area.miki("check", str(self.main)).stdout)

    def test_a_fact_with_no_source_is_found(self):
        self.area.start()
        self.ingest()
        page = self.main / "wiki" / "alpha.md"
        page.write_text(page.read_text(encoding="utf-8") + "\nR-9 is somewhere.\n", encoding="utf-8")
        self.change_alpha("docs/notes/r.md", "# R\n\nR-9 is somewhere.\n")
        self.area.miki("sync", str(self.main))
        self.assertIn("wiki/alpha.md states `R-9` and cites no source", self.area.miki("check", str(self.main)).stdout)

    def test_a_page_of_the_wiki_s_agent_is_a_markdown_file_it_wrote(self):
        self.area.start()
        self.ingest()
        for n, run in enumerate(("echo x > wiki/notes.txt", "mkdir -p wiki/sub && ln -s ../../raw/alpha/docs/notes/orders.md wiki/sub/orders.md")):
            self.change_alpha(f"docs/notes/more-{n}.md", f"# More\n\nM-{n} is one more fact.\n")
            before = self.area.head(self.main)
            done = self.ingest(1, FAKE_RUN=run)
            self.assertEqual(self.area.head(self.main), before, run)
            self.assertIn("which it may not", done.stdout, run)

    def test_a_first_commit_git_refused_is_made_whole_the_next_time(self):
        main = self.area.root / "fresh"
        main.mkdir()
        self.area.git(main, "init", "-q", "-b", "main")
        hook = main / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        self.assertNotEqual(self.area.miki("init", str(main)).returncode, 0)
        hook.unlink()
        self.assertEqual(self.area.miki("init", str(main)).returncode, 0)
        held = self.area.git(main, "ls-tree", "--name-only", "HEAD").split()
        self.assertIn("AGENTS.md", held)
        self.assertIn("miki.json", held)

    def test_a_team_document_staged_and_not_changed_since_is_read(self):
        self.area.start()
        self.ingest()
        team = self.main / "raw" / "docs" / "team.md"
        team.write_text("# Team\n\nT-1 is the team's.\n", encoding="utf-8")
        self.area.git(self.main, "add", "raw/docs/team.md")
        self.ingest()
        self.assertIn("T-1", self.area.git(self.main, "show", "HEAD:raw/docs/team.md"))

    def test_a_file_s_name_in_the_log_is_in_code_font(self):
        self.connect(self.area.root / "team-wiki")
        self.area.commit(self.shop, "Connect")
        self.assertEqual(self.settle().returncode, 0)
        self.assertIn("wrote `docs/adr/002-what-the-stand-in-chose.md`", self.area.git(self.shop, "show", "HEAD:docs/log.md"))

    def test_a_name_is_the_same_in_a_decision_as_on_the_list(self):
        (self.shop / "docs" / "wiki.md").write_text("# shop\n\nSells feed.\n\n## Uses\n\n- Snowflake — the orders\n- GreatGUI — the keys\n", encoding="utf-8")
        found = self.index(MIKI_JUDGE="").stdout  # the decision says Great GUI
        self.assertNotIn("GreatGUI", found)

    def test_a_source_with_a_bad_byte_is_still_read(self):
        self.area.start()
        self.ingest()
        (self.main / "raw" / "docs" / "team.md").write_bytes(b"# Team\n\nB-3 is the team's. caf\xe9\n")
        page = self.main / "wiki" / "team.md"
        page.write_text("- B-3 is the team's. (raw/docs/team.md)\n", encoding="utf-8")
        self.area.miki("sync", str(self.main))
        self.assertNotIn("states `B-3`", self.area.miki("check", str(self.main)).stdout)

    def test_a_large_file_of_code_is_read_for_evidence(self):
        (self.shop / "big.py").write_text("import redis\n" + "# padding\n" * 40_000, encoding="utf-8")
        self.area.commit(self.shop, "A large file")
        self.assertIn("Redis", self.index(MIKI_JUDGE="").stdout)

    def test_a_flag_is_settled_only_by_what_is_committed(self):
        wiki = self.area.root / "team-wiki"
        self.connect(wiki)
        self.area.commit(self.shop, "Connect")
        self.index()
        (self.shop / "app.py").unlink()  # not committed: the commit still uses Slack
        self.index()
        kinds = [json.loads(line)["kind"] for line in (wiki / "flags.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertNotIn("settled", kinds)


class EighthReview(Reviewed):
    """The work on both sides of a run: the person's files and the checkout that passed the check."""

    def set_up_shop(self) -> None:
        self.connect(self.area.root / "team-wiki")
        self.area.commit(self.shop, "Connect")

    def settle(self, **env: str):
        return self.area.miki("settle", str(self.shop), MIKI_JUDGE=str(self.judge), HOME=str(self.home), **env)

    def test_sync_does_not_overwrite_an_ignored_file_that_a_new_source_names(self):
        self.area.start()
        rel = "docs/notes/brief.md"
        (self.main / ".gitignore").write_text(f"raw/alpha/{rel}\n", encoding="utf-8")
        self.area.commit(self.main, "Ignore a draft")
        draft = self.main / "raw/alpha" / rel
        draft.parent.mkdir(parents=True, exist_ok=True)
        draft.write_text("My draft.\n", encoding="utf-8")
        (self.alpha / rel).write_text("# Brief\n", encoding="utf-8")
        self.area.commit(self.alpha, "A new note")
        done = self.area.miki("sync", str(self.main))
        self.assertEqual(draft.read_text(encoding="utf-8"), "My draft.\n")
        self.assertNotEqual(done.returncode, 0)

    def test_a_home_page_removed_during_settle_stays_removed(self):
        self.set_up_shop()
        before = self.area.head(self.shop)
        home = self.shop / "docs/wiki.md"
        done = self.settle(FAKE_RUN=f"mv '{home}' '{self.shop}/moved.md'")
        self.assertFalse(home.exists())
        self.assertEqual(self.area.head(self.shop), before)
        self.assertNotEqual(done.returncode, 0)

    def test_a_hook_that_edits_and_stages_the_page_cannot_change_the_checked_commit(self):
        self.set_up_shop()
        hook = self.shop / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\nsed '/^- Slack/d' docs/wiki.md > new-page\nmv new-page docs/wiki.md\ngit add docs/wiki.md\n", encoding="utf-8")
        hook.chmod(0o755)
        before = self.area.head(self.shop)
        done = self.settle()
        self.assertEqual(self.area.head(self.shop), before, done.stdout)
        self.assertNotEqual(done.returncode, 0)

    def test_a_new_commit_during_a_failed_settle_is_not_rewritten(self):
        self.set_up_shop()
        home = self.shop / "docs/wiki.md"
        done = self.settle(FAKE_RUN=f"echo 'My edit.' >> '{home}' && git -C '{self.shop}' -c user.name=t -c user.email=t@example.invalid commit -qam Mine", FAKE_IN_PAGES="1")
        self.assertTrue(home.read_text(encoding="utf-8").endswith("My edit.\n"), done.stdout)
        self.assertNotEqual(done.returncode, 0)

    def test_sync_preserves_an_untracked_draft_and_an_edited_copy(self):
        self.area.start()
        self.ingest()
        notes = self.main / "raw/alpha/docs/notes"
        draft, edited = notes / "draft.md", notes / "orders.md"
        draft.write_text("Not a copy.\n", encoding="utf-8")
        edited.write_text("My edits.\n", encoding="utf-8")
        self.area.miki("sync", str(self.main))
        self.assertTrue(draft.exists())
        self.assertEqual(edited.read_text(encoding="utf-8"), "My edits.\n")

    def test_a_commit_an_agent_makes_instead_of_leaving_the_edit_is_refused(self):
        self.set_up_shop()
        before = self.area.head(self.shop)
        done = self.settle(FAKE_RUN="git -c user.name=t -c user.email=t@example.invalid commit -q --allow-empty -m Surprise")
        self.assertEqual(self.area.head(self.shop), before, done.stdout)
        self.assertNotEqual(done.returncode, 0)

    def test_sync_leaves_a_deleted_project_home_page_alone(self):
        self.area.start()
        home = self.alpha / "docs/wiki.md"
        home.unlink()
        self.area.miki("sync", str(self.main))
        self.assertFalse(home.exists())

    def test_a_refused_merge_keeps_even_the_old_list_of_pages(self):
        self.set_up_shop()
        self.index()
        home = self.shop / "docs/wiki.md"
        before = home.read_bytes()
        done = self.settle(FAKE_RUN=f"echo 'In progress.' >> '{self.shop}/docs/log.md'")
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(home.read_bytes(), before)

    def test_a_staged_rename_out_of_the_record_is_a_change_to_it(self):
        self.set_up_shop()
        self.area.git(self.shop, "mv", "docs/log.md", "old.md")
        done = self.settle()
        self.assertNotEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.area.calls(), [])

    def test_refresh_preserves_an_authored_link_to_a_note_being_edited(self):
        self.area.start()
        home = self.alpha / "docs/wiki.md"
        note = self.alpha / "docs/notes/orders.md"
        note.write_text("# Orders\n\nF-999 is revised.\n", encoding="utf-8")
        link = "[F-999 — revised calculation](notes/orders.md)"
        home.write_text(home.read_text(encoding="utf-8").replace("## Uses", link + "\n\n## Uses"), encoding="utf-8")
        before = home.read_bytes()
        self.area.miki("sync", str(self.main))
        self.assertEqual(home.read_bytes(), before)

    def test_a_rewritten_wiki_commit_does_not_land_or_get_pushed(self):
        self.area.start()
        remote = self.area.root / "remote.git"
        self.area.git(self.area.root, "init", "-q", "--bare", str(remote))
        self.area.git(self.main, "remote", "add", "origin", str(remote))
        self.area.git(self.main, "push", "-qu", "origin", "HEAD")
        before = self.area.head(self.main)
        hook = self.main / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\necho '- Unsupported: 888.' >> wiki/index.md\ngit add wiki/index.md\n", encoding="utf-8")
        hook.chmod(0o755)
        done = self.area.miki("ingest", str(self.main))
        self.assertEqual(self.area.head(self.main), before, done.stdout)
        self.assertEqual(self.area.git(remote, "rev-parse", "main").strip(), before)
        self.assertNotEqual(done.returncode, 0)

    def test_a_pull_request_is_handed_over_whole_or_not_at_all(self):
        self.by_pull_request()
        home, log = self.shop / "docs/wiki.md", self.shop / "docs/log.md"
        before = log.read_bytes()
        for commit in (False, True):
            with self.subTest(commit=commit):
                action = f"echo 'My edit.' >> '{home}'"
                if commit:
                    action += f" && git -C '{self.shop}' -c user.name=t -c user.email=t@example.invalid commit -qam Mine"
                done = self.settle(FAKE_RUN=action)
                self.assertNotEqual(done.returncode, 0, done.stdout)
                self.assertTrue(home.read_text(encoding="utf-8").endswith("My edit.\n"))
                self.assertEqual(log.read_bytes(), before)
                self.area.git(self.shop, "restore", "--", "docs/wiki.md")

    def test_a_folder_can_be_replaced_by_a_document_and_back(self):
        self.area.start()
        path = self.alpha / "docs/reference"
        target = self.main / "raw/alpha/docs/reference"
        path.mkdir()
        (path / "intro.md").write_text("# Intro\n", encoding="utf-8")
        self.area.commit(self.alpha, "Start a folder")
        self.ingest()
        (path / "intro.md").unlink()
        path.rmdir()
        path.write_text("One document.\n", encoding="utf-8")
        self.area.commit(self.alpha, "Just a document")
        for command in ("sync", "ingest"):
            done = self.area.miki(command, str(self.main))
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertEqual(target.read_bytes(), path.read_bytes())
        path.unlink()
        path.mkdir()
        (path / "intro.md").write_text("# Back\n", encoding="utf-8")
        self.area.commit(self.alpha, "A folder again")
        self.ingest()
        self.assertEqual((target / "intro.md").read_bytes(), b"# Back\n")

    def test_a_heading_does_not_exempt_the_next_paragraph_from_citing_a_source(self):
        self.area.miki("init", str(self.main))
        for gap in ("\n", "\n\n"):
            (self.main / "wiki/index.md").write_text("## Limits" + gap + "Retries are 999.\n", encoding="utf-8")
            self.assertIn("states `999` and cites no source", self.area.miki("check", str(self.main)).stdout)

    def test_a_citation_uses_the_whole_filename_including_spaces_and_digits(self):
        self.area.miki("init", str(self.main))
        (self.main / "raw/docs/prices 2025.md").write_text("B-3 is current.\n", encoding="utf-8")
        page = self.main / "wiki/index.md"
        page.write_text("- B-3 is current. (raw/docs/prices 2025.md)\n", encoding="utf-8")
        found = self.area.miki("check", str(self.main))
        self.assertEqual(found.returncode, 0, found.stdout)
        page.write_text("- B-3 costs 999. (raw/docs/prices 2025.md)\n", encoding="utf-8")
        self.assertIn("states `999`", self.area.miki("check", str(self.main)).stdout)

    def test_a_fact_in_text_with_a_bad_byte_stays_owed(self):
        self.area.miki("init", str(self.main))
        (self.main / "raw/docs/team.md").write_bytes(b"B-3 is the team's. caf\xe9\n")
        page = self.main / "wiki/index.md"
        page.write_text("# Wiki\n\n- B-3 is the team's. (raw/docs/team.md)\n", encoding="utf-8")
        self.area.commit(self.main, "Team note and page")
        self.ingest(MIKI_AGENT="true")
        page.write_text("# Wiki\n\n- Team. (raw/docs/team.md)\n", encoding="utf-8")
        self.assertIn("which the wiki stated before and does not now", self.area.miki("check", str(self.main)).stdout)

    def test_an_ingest_counts_what_was_left_out_and_does_not_list_it(self):
        self.area.miki("init", str(self.main))
        (self.main / "raw/docs/team.md").write_text("Q-42 is open.\n", encoding="utf-8")
        said = self.ingest(MIKI_AGENT="true").stdout
        self.assertIn("0 finding(s) left open.\n1 source file(s) state more than the wiki does, left out by the rules. findings.jsonl names them.\n", said)
        self.assertNotIn("Q-42", said)
        self.assertEqual(self.area.log()[-1]["files"], ["raw/docs/team.md"])

    def test_a_link_destination_does_not_count_as_stating_a_source_fact(self):
        self.area.miki("init", str(self.main))
        (self.main / "raw/docs/team.md").write_text("Q-42 is open.\n", encoding="utf-8")
        (self.main / "wiki/index.md").write_text("[Team](Q-42)\n", encoding="utf-8")
        self.assertIn("states `Q-42`, which the wiki does not", self.area.miki("check", str(self.main)).stdout)

    def test_add_retry_reports_an_uncommitted_starter_page(self):
        self.area.miki("init", str(self.main))
        project = self.repo("gamma", {"docs/wiki.md": "# gamma\n\n## Uses\n"})
        hook = project / ".git/hooks/commit-msg"
        hook.write_text('#!/bin/sh\ngrep -q "Start the status page" "$1" && exit 1\nexit 0\n', encoding="utf-8")
        hook.chmod(0o755)
        self.assertNotEqual(self.area.miki("add", str(self.main), str(project)).returncode, 0)
        hook.unlink()
        done = self.area.miki("add", str(self.main), str(project))
        self.assertNotEqual(done.returncode, 0, done.stdout)
        self.assertIn("docs/status.md", done.stdout)
        self.assertIn("?? docs/status.md", self.area.git(project, "status", "--porcelain"))

    def test_ingest_handles_team_documents_changing_between_file_and_folder(self):
        self.area.miki("init", str(self.main))
        item = self.main / "raw/docs/reference"
        item.mkdir()
        (item / "intro.md").write_text("Intro\n", encoding="utf-8")
        self.ingest(MIKI_AGENT="true")
        (item / "intro.md").unlink()
        item.rmdir()
        item.write_text("One file.\n", encoding="utf-8")
        self.ingest(MIKI_AGENT="true")
        self.assertEqual(self.area.git(self.main, "show", "HEAD:raw/docs/reference"), "One file.\n")
        item.unlink()
        item.mkdir()
        (item / "intro.md").write_text("Another intro\n", encoding="utf-8")
        self.ingest(MIKI_AGENT="true")
        self.assertEqual(self.area.git(self.main, "show", "HEAD:raw/docs/reference/intro.md"), "Another intro\n")

    def test_a_team_document_excluded_by_committed_rules_cannot_silently_disappear(self):
        self.area.miki("init", str(self.main))
        ignore = self.main / ".gitignore"
        ignore.write_text("raw/docs/local.md\n", encoding="utf-8")
        self.area.commit(self.main, "Private notes")
        before = self.area.head(self.main)
        ignore.write_text("", encoding="utf-8")
        (self.main / "raw/docs/local.md").write_text("My note.\n", encoding="utf-8")
        done = self.area.miki("ingest", str(self.main), MIKI_AGENT="true")
        self.assertNotEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.area.head(self.main), before)

    def test_ingest_accepts_a_copy_synced_despite_a_wiki_ignore_pattern(self):
        self.area.start()
        (self.main / ".gitignore").write_text("*.pdf\n", encoding="utf-8")
        self.area.commit(self.main, "Ignore local PDFs")
        (self.alpha / "docs/spec.pdf").write_bytes(b"%PDF-1.4\n")
        self.area.commit(self.alpha, "Spec")
        self.assertEqual(self.area.miki("sync", str(self.main)).returncode, 0)
        self.ingest()
        self.assertIn("raw/alpha/docs/spec.pdf", self.area.git(self.main, "ls-files").split())

    def test_a_refresh_hook_cannot_publish_a_draft_from_the_project(self):
        self.area.start()
        notes = self.alpha / "docs/notes"
        (notes / "new.md").write_text("# New\n\nA new note.\n", encoding="utf-8")
        self.area.commit(self.alpha, "A new note")
        draft = notes / "mine.md"
        draft.write_text("Draft only.\n", encoding="utf-8")
        hook = self.alpha / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\ngit add docs\n", encoding="utf-8")
        hook.chmod(0o755)
        self.ingest()
        self.assertNotIn("docs/notes/mine.md", self.area.git(self.alpha, "ls-files"))
        self.assertNotIn("raw/alpha/docs/notes/mine.md", self.area.git(self.main, "ls-files"))
        self.assertEqual(draft.read_bytes(), b"Draft only.\n")

    def test_a_spaced_citation_does_not_take_facts_from_a_directory_with_its_first_word(self):
        self.area.miki("init", str(self.main))
        docs = self.main / "raw/docs"
        (docs / "prices").mkdir()
        (docs / "prices/archive.md").write_text("Price: 999.\n", encoding="utf-8")
        (docs / "prices 2025.md").write_text("Free.\n", encoding="utf-8")
        page = self.main / "wiki/index.md"
        page.write_text("Price: 999. (raw/docs/prices 2025.md)\n", encoding="utf-8")
        self.assertIn("states `999`", self.area.miki("check", str(self.main)).stdout)

    def test_case_only_rename_keeps_the_document_in_the_same_ingest(self):
        self.area.start()
        guide = self.alpha / "docs/Guide.md"
        guide.write_text("# Guide\n", encoding="utf-8")
        self.area.commit(self.alpha, "Guide")
        self.ingest()
        self.area.git(self.alpha, "mv", "docs/Guide.md", "docs/temp.md")
        self.area.git(self.alpha, "mv", "docs/temp.md", "docs/guide.md")
        self.area.commit(self.alpha, "Use lower case")
        self.ingest()
        tree = self.area.git(self.main, "ls-tree", "-r", "--name-only", "HEAD").splitlines()
        self.assertIn("raw/alpha/docs/guide.md", tree)
        self.assertNotIn("raw/alpha/docs/Guide.md", tree)

    def test_sync_and_ingest_compare_raw_bytes_even_when_a_clean_filter_hides_the_edit(self):
        self.area.start()
        self.ingest()
        rel = "raw/alpha/docs/notes/orders.md"
        copy = self.main / rel
        (self.main / ".gitattributes").write_text(f"{rel} filter=notes\n", encoding="utf-8")
        self.area.git(self.main, "config", "filter.notes.clean", "sed 's/draft/cents/g'")
        self.area.commit(self.main, "Filter draft lines")
        mine = copy.read_bytes().replace(b"cents", b"draft")
        copy.write_bytes(mine)
        self.assertEqual(self.area.git(self.main, "status", "--porcelain"), "")
        (self.alpha / "docs/notes/orders.md").write_text("# Updated\n", encoding="utf-8")
        self.area.commit(self.alpha, "Update orders")
        for command in ("sync", "ingest"):
            with self.subTest(command=command):
                done = self.area.miki(command, str(self.main))
                self.assertEqual(copy.read_bytes(), mine)
                self.assertNotEqual(done.returncode, 0)

    def test_a_hidden_home_page_edit_is_not_a_generated_list(self):
        self.set_up_shop()
        (self.shop / ".gitattributes").write_text("docs/wiki.md filter=private\n", encoding="utf-8")
        self.area.git(self.shop, "config", "filter.private.clean", "sed 's/meal/feed/g'")
        self.area.commit(self.shop, "Filter a local edit")
        home = self.shop / "docs/wiki.md"
        mine = home.read_bytes().replace(b"feed", b"meal")
        done = self.settle(FAKE_IN_PAGES="1", FAKE_RUN=f"sed -i.bak 's/feed/meal/g' '{home}'")
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(home.read_bytes(), mine)

    def test_a_missing_spaced_document_cannot_turn_into_a_folder_citation(self):
        self.area.miki("init", str(self.main))
        docs = self.main / "raw/docs"
        (docs / "prices").mkdir()
        (docs / "prices/archive.md").write_text("Price: 999.\n", encoding="utf-8")
        page = self.main / "wiki/index.md"
        page.write_text("Price: 999. (raw/docs/prices today.md)\n", encoding="utf-8")
        self.assertIn("which is gone", self.area.miki("check", str(self.main)).stdout)

    def test_add_cannot_commit_a_private_draft_through_a_hook(self):
        self.area.miki("init", str(self.main))
        project = self.repo("gamma", {"docs/log.md": "# Log\n", "docs/wiki.md": "# Gamma\n\n## Uses\n"})
        draft = project / "docs/notes/private.md"
        draft.parent.mkdir()
        draft.write_text("Not for the wiki.\n", encoding="utf-8")
        hook = project / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\ngit add docs\n", encoding="utf-8")
        hook.chmod(0o755)
        done = self.area.miki("add", str(self.main), str(project))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertNotIn("private.md", self.area.git(project, "ls-tree", "-r", "--name-only", "HEAD"))
        self.assertEqual(draft.read_bytes(), b"Not for the wiki.\n")
        self.ingest()
        self.assertNotIn("private.md", self.area.git(self.main, "ls-files"))

    def test_sync_then_ingest_of_a_case_only_rename_with_new_text(self):
        self.area.start()
        guide = self.alpha / "docs/Guide.md"
        guide.write_text("# Guide\n", encoding="utf-8")
        self.area.commit(self.alpha, "Guide")
        self.ingest()
        self.area.git(self.alpha, "mv", "docs/Guide.md", "docs/temp.md")
        self.area.git(self.alpha, "mv", "docs/temp.md", "docs/guide.md")
        (self.alpha / "docs/guide.md").write_text("# Revised\n", encoding="utf-8")
        self.area.commit(self.alpha, "Use lower case and revise")
        for _ in range(2):
            done = self.area.miki("sync", str(self.main))
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.ingest()
        self.assertIn("raw/alpha/docs/guide.md", self.area.git(self.main, "ls-tree", "-r", "--name-only", "HEAD").splitlines())
        self.assertEqual(self.area.git(self.main, "show", "HEAD:raw/alpha/docs/guide.md"), "# Revised\n")
        done = self.area.miki("sync", str(self.main))  # the old casing is no longer tracked
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.area.git(self.main, "status", "--porcelain"), "")

    def test_a_missing_document_in_a_pair_of_citations_is_not_a_folder(self):
        self.area.miki("init", str(self.main))
        docs = self.main / "raw/docs"
        (docs / "prices").mkdir()
        (docs / "prices/archive.md").write_text("Price: 999.\n", encoding="utf-8")
        (docs / "terms.md").write_text("Payment terms.\n", encoding="utf-8")
        for join in (" and ", ", ", "; ", " or "):
            text = "Price: 999. (raw/docs/prices today.md" + join + "raw/docs/terms.md)\n"
            (self.main / "wiki/index.md").write_text(text, encoding="utf-8")
            self.assertIn("prices today.md, which is gone", self.area.miki("check", str(self.main)).stdout)

    def test_a_pull_request_includes_the_checked_edit_even_when_a_filter_hides_it(self):
        self.by_pull_request()
        self.say("- Spock — messages\n")
        self.index()
        (self.shop / ".gitattributes").write_text("docs/wiki.md filter=local\n", encoding="utf-8")
        self.area.commit(self.shop, "Start with a current list")
        self.area.git(self.shop, "config", "filter.local.clean", "sed s/Slack/Spock/g")
        agent = self.area.root / "edit.sh"
        agent.write_text("#!/bin/sh\nsed 's/Spock/Slack/g' docs/wiki.md > new && mv new docs/wiki.md\n", encoding="utf-8")
        agent.chmod(0o755)
        done = self.settle(MIKI_AGENT=str(agent))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("- Slack", (self.shop / "docs/wiki.md").read_text(encoding="utf-8"))

    def test_a_staged_team_document_rename_can_also_change_its_text(self):
        self.area.miki("init", str(self.main))
        doc = self.main / "raw/docs/Guide.md"
        doc.write_text("Old\n", encoding="utf-8")
        self.ingest(MIKI_AGENT="true")
        self.area.git(self.main, "mv", "raw/docs/Guide.md", "raw/docs/temp.md")
        self.area.git(self.main, "mv", "raw/docs/temp.md", "raw/docs/guide.md")
        (self.main / "raw/docs/guide.md").write_text("Updated\n", encoding="utf-8")
        self.area.git(self.main, "add", "raw/docs/guide.md")
        self.ingest(MIKI_AGENT="true")
        self.assertIn("raw/docs/guide.md", self.area.git(self.main, "ls-tree", "-r", "--name-only", "HEAD").splitlines())
        self.assertEqual(self.area.git(self.main, "show", "HEAD:raw/docs/guide.md"), "Updated\n")

    def test_a_generated_only_list_is_committed_when_sync_reads_the_project(self):
        self.area.start()
        (self.alpha / "docs/notes/later.md").write_text("# Later\n\nA later note.\n", encoding="utf-8")
        self.area.commit(self.alpha, "Later")
        self.area.miki("index", str(self.alpha))
        self.assertEqual(self.area.miki("sync", str(self.main)).returncode, 0)
        self.assertIn("notes/later.md", self.area.git(self.alpha, "show", "HEAD:docs/wiki.md"))

    def test_directory_prefix_never_proves_a_missing_apostrophe_citation(self):
        self.area.miki("init", str(self.main))
        docs = self.main / "raw/docs"
        (docs / "Manager").mkdir()
        (docs / "Manager/archive.md").write_text("Price: 999.\n", encoding="utf-8")
        (docs / "terms.md").write_text("Payment terms.\n", encoding="utf-8")
        page = self.main / "wiki/index.md"
        page.write_text("Price: 999. (raw/docs/Manager's Guide.md and raw/docs/terms.md)\n", encoding="utf-8")
        self.assertIn("which is gone", self.area.miki("check", str(self.main)).stdout)
        (docs / "Manager's Guide.md").write_text("Price: 999.\n", encoding="utf-8")
        done = self.area.miki("check", str(self.main))
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_two_sources_joined_by_a_plus_are_distinct(self):
        self.area.miki("init", str(self.main))
        for name in ("policy", "terms"):
            (self.main / f"raw/docs/{name}.md").write_text("Price: 999.\n", encoding="utf-8")
        (self.main / "wiki/index.md").write_text("Price: 999. (raw/docs/policy.md + raw/docs/terms.md)\n", encoding="utf-8")
        done = self.area.miki("check", str(self.main))
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_sync_can_reverse_its_own_deletion_before_ingest(self):
        self.area.start()
        self.ingest()
        path = self.alpha / "docs/notes/orders.md"
        original = path.read_bytes()
        path.unlink()
        self.area.commit(self.alpha, "Remove note")
        self.assertEqual(self.area.miki("sync", str(self.main)).returncode, 0)
        path.write_bytes(original)
        self.area.commit(self.alpha, "Restore note")
        done = self.area.miki("sync", str(self.main))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual((self.main / "raw/alpha/docs/notes/orders.md").read_bytes(), original)

    def test_a_synced_case_only_rename_can_be_deleted_before_ingest(self):
        self.area.start()
        (self.alpha / "docs/Guide.md").write_text("# Guide\n", encoding="utf-8")
        self.area.commit(self.alpha, "Guide")
        self.ingest()
        self.area.git(self.alpha, "mv", "docs/Guide.md", "docs/temp.md")
        self.area.git(self.alpha, "mv", "docs/temp.md", "docs/guide.md")
        (self.alpha / "docs/guide.md").write_text("# Revised\n", encoding="utf-8")
        self.area.commit(self.alpha, "Rename guide")
        self.assertEqual(self.area.miki("sync", str(self.main)).returncode, 0)
        (self.alpha / "docs/guide.md").unlink()
        self.area.commit(self.alpha, "Remove guide")
        done = self.area.miki("sync", str(self.main))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertFalse((self.main / "raw/alpha/docs/guide.md").exists())

    def test_sync_follows_a_change_to_the_case_of_a_directory(self):
        self.area.start()
        (self.alpha / "docs/API").mkdir()
        (self.alpha / "docs/API/intro.md").write_text("# Intro\n", encoding="utf-8")
        self.area.commit(self.alpha, "API")
        self.ingest()
        self.area.git(self.alpha, "mv", "docs/API", "docs/temp")
        self.area.git(self.alpha, "mv", "docs/temp", "docs/api")
        self.area.commit(self.alpha, "Lowercase")
        done = self.area.miki("sync", str(self.main))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("api", [p.name for p in (self.main / "raw/alpha/docs").iterdir()])
        self.ingest()
        self.assertIn("raw/alpha/docs/api/intro.md", self.area.git(self.main, "ls-files").split())

    def test_sync_removes_a_generated_link_to_a_discarded_draft(self):
        self.area.start()
        before = self.area.head(self.alpha)
        draft = self.alpha / "docs/notes/draft.md"
        draft.write_text("# Draft\n", encoding="utf-8")
        self.area.miki("index", str(self.alpha))
        home = self.alpha / "docs/wiki.md"
        self.assertIn("notes/draft.md", home.read_text(encoding="utf-8"))
        draft.unlink()
        self.assertEqual(self.area.miki("sync", str(self.main)).returncode, 0)
        self.assertNotIn("notes/draft.md", home.read_text(encoding="utf-8"))
        self.assertEqual(self.area.head(self.alpha), before)

    def test_sync_recognizes_the_exact_page_index_generated_from_committed_docs(self):
        self.area.start()
        home = self.alpha / "docs/wiki.md"
        page = self.alpha / "docs/notes/added.md"
        page.write_text("# 2. Added\n\nA note.\n", encoding="utf-8")
        link = "[ADR 002: Added](notes/added.md)"
        home.write_text(home.read_text(encoding="utf-8").replace("## Uses", link + "\n\n## Uses"), encoding="utf-8")
        self.area.commit(self.alpha, "New note and a label the note does not use")
        self.area.miki("index", str(self.alpha))
        generated = home.read_text(encoding="utf-8")
        self.assertNotIn(link, generated)
        self.assertIn("- [2. Added](notes/added.md)", generated)
        done = self.area.miki("sync", str(self.main))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.area.git(self.alpha, "show", "HEAD:docs/wiki.md"), generated)


if __name__ == "__main__":
    unittest.main()
