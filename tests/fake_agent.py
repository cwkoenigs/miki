"""A stand-in for the agent, for the fast tests. miki runs it in the wiki repo with the request as its
one argument, through MIKI_AGENT.

It writes one page per project, wiki/<project>.md, with every line of the project's docs/ and its
source. It leaves out everything else, such as the README and the changelog. Each run builds the
pages fresh, so a changed or removed fact is handled.

    MIKI_TEST_CALLS=FILE   add the request to FILE, one line per call
    FAKE_MISTAKE=1         on an ingest, also state an id no source has, for the check to catch
    FAKE_NO_DOCS_LINK=1    on an ingest, leave the links to each project's docs and to the status page out of the index
"""

import os
import sys
from pathlib import Path

request = sys.argv[1]
if request.startswith("Describe."):  # asked in a project, not in the wiki: say what it is and uses, and stop
    home = Path("docs/wiki.md")
    mark = "<!-- miki:pages:start -->"
    home.write_text(home.read_text(encoding="utf-8").replace(mark, "A stand-in project.\n\n## Uses\n\n" + mark), encoding="utf-8")
    if os.environ.get("MIKI_TEST_DESCRIBED"):
        with open(os.environ["MIKI_TEST_DESCRIBED"], "a", encoding="utf-8") as asked:
            asked.write(Path.cwd().name + "\n")
    sys.exit(0)
if os.environ.get("MIKI_TEST_CALLS"):
    with open(os.environ["MIKI_TEST_CALLS"], "a", encoding="utf-8") as calls:
        calls.write(request + "\n")

wiki = Path("wiki")
for page in wiki.glob("*.md"):
    if page.name not in ("index.md", "status.md"):  # status.md is miki's
        page.unlink()
names = []
for project in sorted(p for p in Path("raw").iterdir() if p.is_dir() and p.name != "docs"):
    facts = [f"- {line.strip()} ({source.as_posix()})"
             for source in sorted(project.glob("docs/**/*.md")) if source.name != "status.md"  # what is open is left out
             for line in source.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]
    if facts:
        if request.startswith("Ingest.") and os.environ.get("FAKE_MISTAKE") and not names:
            facts.append(f"- `Z-9` is the newest id. {facts[0][facts[0].rindex('('):]}")
        (wiki / f"{project.name}.md").write_text(f"# {project.name}\n\n" + "\n".join(facts) + "\n", encoding="utf-8")
        names.append(project.name)
bare = os.environ.get("FAKE_NO_DOCS_LINK") and request.startswith("Ingest.")
homes = [] if bare else [p.name for p in sorted(Path("raw").iterdir()) if (p / "docs" / "wiki.md").is_file()]
(wiki / "index.md").write_text("# Wiki\n\n" + "".join(f"- [{n}]({n}.md)\n" for n in names)
                               + "".join(f"- [{n}'s docs](../raw/{n}/docs/wiki.md)\n" for n in homes)
                               + ("" if bare else "- [What is open](status.md)\n"), encoding="utf-8")
