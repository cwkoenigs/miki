"""Fast tests of miki open: how a document is shown, and what the server gives and refuses. No model is called."""

import http.client
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import view  # noqa: E402


def shown(text: str) -> str:
    return view.Page(text, lambda place, image: place if place.startswith(("https:", "#", "/ok")) else None).html


class Markdown(unittest.TestCase):
    def has(self, text: str, *parts: str) -> None:
        for part in parts:
            self.assertIn(part, shown(text))

    def test_the_words_of_a_line(self):
        self.has("a **b** *c* _d_ ~~e~~ `f<g>`", "<strong>b</strong>", "<em>c</em>", "<em>d</em>", "<del>e</del>", "<code>f&lt;g&gt;</code>")
        self.has("snake_case_name and 2 * 3 * 4", "<p>snake_case_name and 2 * 3 * 4</p>")
        self.has("`**not bold**` and \\*plain\\*", "<code>**not bold**</code> and *plain*")
        self.has("[a `b`](https://x.test/c_d_e)", '<a href="https://x.test/c_d_e" rel="noopener noreferrer">a <code>b</code></a>')
        self.has("see https://x.test/a.", '>https://x.test/a</a>.')
        self.has("[one][two]\n\n[two]: https://x.test/", 'href="https://x.test/"')
        self.has("![badge](https://x.test/b.svg)", '<a href="https://x.test/b.svg" rel="noopener noreferrer">badge</a>')
        self.has("one  \ntwo<br>three", "one<br>\ntwo<br>three")
        self.has("*a **b* c**", "<strong>b* c</strong>")  # never one tag across the edge of another

    def test_blocks(self):
        self.has("# A `b` C\n\n## A\n\n## A", '<h1 id="a-b-c">', '<h2 id="a">', '<h2 id="a-1">')
        self.has("```py\n# not a heading\n<b>\n```", "<pre><code># not a heading\n&lt;b&gt;</code></pre>")
        self.has("| a | b |\n|---|--:|\n| 1 \\| 2 | `x` |", "<th>a</th>", "<td>1 | 2</td>", "<td class=right><code>x</code></td>")
        self.has("> one\n> - two", "<blockquote><p>one</p>\n<ul><li>two</li></ul></blockquote>")
        self.has("---\nname: x\n---\n# T", '<pre class="front">name: x</pre>', "<h1")
        self.assertNotIn("hidden", shown("a <!-- hidden --> b\n<!--\nhidden\n-->\nc"))

    def test_lists(self):
        self.has("- a\n  - b\n    more\n- c", "<ul><li>a\n<ul><li>b\nmore</li></ul></li>\n<li>c</li></ul>")
        self.has("1. a\n\n   b\n2. c", "<ol><li><p>a</p>\n<p>b</p></li>\n<li><p>c</p></li></ol>")
        self.has("3. a\n   ```\n   code\n   ```\n4. b", '<ol start="3">', "<pre><code>code</code></pre>", "<li>b</li>")
        self.has("- [x] done\n- [ ] not", "disabled checked> done", "disabled> not")
        self.has("words\n- item", "<p>words</p>\n<ul>")

    def test_a_document_runs_nothing(self):
        said = shown('<script>alert(1)</script>\n\n<img src=x onerror="alert(1)">\n\n[a](javascript:alert(1)) ![b](javascript:x)\n\n'
                     '<b onclick="x">c</b> <details open ontoggle=x>\n\n[d](https://x.test/"onmouseover="x)\n\n\x001\x00')  # fmt: skip
        for part in ("<script", "<img", "javascript:x\"", "<b onclick", "<details open", '"onmouseover="', "\x00"):
            self.assertNotIn(part, said)

    def test_odd_documents_are_still_shown(self):
        for text in ("", "```\nnever closed", "- " * 60 + "deep", ">" * 200 + " deep", "|\n|-|", "[" * 3000, "*" * 3000, "<!-- never closed", "1. " * 50, "`" * 999):
            shown(text)


class Served(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.main = Path(folder.name).resolve() / "wiki"
        for rel, text in {
            "miki.json": json.dumps({"projects": {"alpha": "../alpha", "beta": "../beta"}}),
            "wiki/index.md": "# Wiki\n\n[alpha](projects/alpha.md) [topic](uv.md)",
            "wiki/uv.md": "# uv\n\nBoth use it. (raw/alpha/docs/a.md)",
            "wiki/projects/alpha.md": "# About alpha",
            "raw/alpha/README.md": "# Alpha barn\n\n[a](docs/a.md#one) [code](lib/x.py) [out](../../../secret.md) ![p](docs/p.png)",
            "raw/alpha/docs/a.md": "# Page A\n\n## One\n\nThe zebra is striped.",
            "raw/alpha/docs/look.html": "<script>1</script>",
            "raw/beta/docs/wiki.md": "# Beta home",
            "secret.md": "# secret",
            "compared/alpha.json": json.dumps({"done": True, "verdicts": [
                {"disagree": True, "topic": "Colour <b>", "why": "Red, then blue.", "a": {"file": "docs/a.md", "line": 5, "quote": "zebra is striped"}, "b": {"file": "gone.md", "line": 1, "quote": "zebra is plain"}},
                {"disagree": False, "topic": "Not one", "why": "", "a": {}, "b": {}}]}),
            "drift.json": json.dumps({"done": False, "found": [{"topic": "Paint <b>", "by": "most", "answers": 2, "drift": ["beta"], "excused": [], "sides": [
                {"project": "alpha", "file": "docs/a.md", "line": 5, "decision": "Red <i>."}, {"project": "beta", "file": "gone.md", "line": 1, "decision": "Blue."}]}]}),
        }.items():  # fmt: skip
            (self.main / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.main / rel).write_text(text, encoding="utf-8")
        (self.main / "raw/alpha/docs/p.png").write_bytes(b"\x89PNG\x00")
        (self.main.parent / "outside.md").write_text("# outside", encoding="utf-8")
        (self.main / "raw/alpha/docs/link.md").symlink_to(self.main.parent / "outside.md")
        self.server = view.serve(view.Wiki(self.main), 0)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def get(self, path: str, code: int = 200, method: str = "GET", host: str = "") -> tuple[str, dict]:
        ask = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        ask.request(method, path, headers={"Host": host} if host else {})
        said = ask.getresponse()
        body = said.read().decode("utf-8", "replace")
        ask.close()
        self.assertEqual(said.status, code, path + "\n" + body)
        return body, dict(said.getheaders())

    def test_a_project_opens_on_its_readme_with_its_documents_beside_it(self):
        self.assertIn('<a href="/raw/alpha/">alpha</a> <a href="/wiki/uv.md">topic</a>', self.get("/")[0])
        self.assertEqual(self.get("/raw/alpha/", 302)[1]["Location"], "/raw/alpha/README.md")
        page = self.get("/raw/alpha/README.md")[0]
        for part in ('<h1 id="alpha-barn">', '<a href="/raw/alpha/docs/a.md">Page A</a>', '<a href="/raw/alpha/docs/a.md#one">a</a>',
                     'title="lib/x.py is not in the wiki">code</span>', '<img src="/raw/alpha/docs/p.png"', "What the wiki says", "Disagreements (1)"):  # fmt: skip
            self.assertIn(part, page)
        self.assertNotIn('href="/secret.md"', page)
        self.assertEqual(self.get("/raw/beta/", 302)[1]["Location"], "/raw/beta/docs/wiki.md")  # no README: its docs home

    def test_beside_a_project_is_that_project_with_each_folder_set_in(self):
        (self.main / "raw/alpha/docs/adr").mkdir()
        (self.main / "raw/alpha/docs/adr/001-a.md").write_text("# First choice", encoding="utf-8")
        (self.main / "raw/alpha/docs/adr/000-template.md").write_text("# NNN", encoding="utf-8")
        beside = self.get("/raw/alpha/README.md")[0].split("<nav", 1)[1].split("</nav>", 1)[0]
        self.assertIn("<details><summary>adr (1)</summary><ul>", beside)
        self.assertNotIn("beta", beside)
        self.assertNotIn("<summary>docs", beside)
        self.assertIn('<li><a href="/raw/alpha/docs/a.md">Page A</a></li>', beside.split("<h2>Folders")[0])  # in docs/ itself: in no folder
        self.assertIn("<details open><summary>adr (1)", self.get("/raw/alpha/docs/adr/001-a.md")[0])  # where the reader is
        self.assertIn('<a href="/raw/beta/">beta</a>', self.get("/")[0])

    def test_a_source_the_wiki_names_is_a_link(self):
        self.assertIn('href="/raw/alpha/docs/a.md">raw/alpha/docs/a.md</a>)', self.get("/wiki/uv.md")[0])

    def test_what_is_on_disk_now_is_what_shows(self):
        self.get("/raw/alpha/docs/a.md")
        (self.main / "raw/alpha/docs/a.md").write_text("# Renamed page", encoding="utf-8")
        self.assertIn(">Renamed page</a>", self.get("/raw/alpha/README.md")[0])

    def test_disagreements_and_search(self):
        page = self.get("/compared/alpha")[0]
        self.assertIn("Colour &lt;b&gt;", page)
        self.assertIn('<a href="/raw/alpha/docs/a.md">docs/a.md, line 5</a>', page)
        self.assertNotIn("Not one", page)
        self.get("/compared/beta", 404)
        found = self.get("/search?q=zebra+STRIPED")[0]
        self.assertIn("1 document with", found)
        self.assertIn("The zebra is striped.", found)
        self.assertEqual(view.plain("- [a](b.md) **c** `d`"), "a c d")
        self.assertIn("&lt;script&gt;", self.get("/search?q=%3Cscript%3E")[0])

    def test_where_the_projects_differ_is_a_page_when_they_were_compared(self):
        self.assertIn('<a href="/drift">Drift (1)</a>', self.get("/")[0])
        page = self.get("/drift")[0]
        for said in ("Paint &lt;b&gt;", "Red &lt;i&gt;.", "<strong>beta</strong> against most projects", '<a href="/raw/alpha/docs/a.md">alpha, docs/a.md, line 5</a>', "did not finish"):
            self.assertIn(said, page)
        (self.main / "drift.json").write_text("{", encoding="utf-8")
        self.get("/drift", 404)
        self.assertNotIn("/drift", self.get("/")[0])

    def test_only_the_wiki_is_shown_and_only_to_this_machine(self):
        for path in ("/secret.md", "/miki.json", "/raw/../secret.md", "/raw/%2e%2e/secret.md", "/raw/alpha/docs/link.md", "/.git/config", "/raw/alpha/.x", "//etc/passwd",
                     "/raw/alpha/%00", "/compared/../secret"):  # fmt: skip
            self.assertNotIn("<h1 id=", self.get(path, 404)[0])
        self.get("/", 403, host="evil.test")
        self.get("/", 501, method="POST")
        self.assertEqual(self.server.server_address[0], "127.0.0.1")

    def test_a_page_may_run_no_script(self):
        self.assertIn("default-src 'none'", self.get("/")[1]["Content-Security-Policy"])
        page, given = self.get("/raw/alpha/docs/look.html")
        self.assertTrue(given["Content-Security-Policy"].startswith("sandbox;"))
        self.assertNotIn("allow-scripts", given["Content-Security-Policy"])


if __name__ == "__main__":
    unittest.main()
