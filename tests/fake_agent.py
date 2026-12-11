"""A stand-in for the agent, for the fast tests. miki runs it in the wiki repo with the request as its
one argument, through MIKI_AGENT.

It writes one page per project, wiki/<project>.md, with every line of the project's docs/ and its
source. It leaves out everything else, such as the README and the changelog. Each run builds the
pages fresh, so a changed or removed fact is handled.

    MIKI_TEST_CALLS=FILE   add the request to FILE, one line per call
    FAKE_MISTAKE=1         on an ingest, also state an id no source has, for the check to catch
"""

import os
import sys
from pathlib import Path

request = sys.argv[1]
if os.environ.get("MIKI_TEST_CALLS"):
    with open(os.environ["MIKI_TEST_CALLS"], "a", encoding="utf-8") as calls:
        calls.write(request + "\n")

wiki = Path("wiki")
for page in wiki.glob("*.md"):
    if page.name != "index.md":
        page.unlink()
names = []
for project in sorted(p for p in Path("raw").iterdir() if p.is_dir() and p.name != "docs"):
    facts = [f"- {line.strip()} ({source.as_posix()})"
             for source in sorted(project.glob("docs/**/*.md"))
             for line in source.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]
    if facts:
        if request.startswith("Ingest.") and os.environ.get("FAKE_MISTAKE") and not names:
            facts.append(f"- `Z-9` is the newest id. {facts[0][facts[0].rindex('('):]}")
        (wiki / f"{project.name}.md").write_text(f"# {project.name}\n\n" + "\n".join(facts) + "\n", encoding="utf-8")
        names.append(project.name)
(wiki / "index.md").write_text("# Wiki\n\n" + "".join(f"- [{n}]({n}.md)\n" for n in names), encoding="utf-8")
