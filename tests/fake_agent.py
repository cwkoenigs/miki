"""A stand-in for the agent, for the fast tests. miki runs it in the wiki repo with the request as its
one argument, through MIKI_AGENT.

It writes one page per project, wiki/<project>.md, with every line of the project's docs/ and its
source. It leaves out everything else, such as the README and the changelog. Each run builds the
pages fresh, so a changed or removed fact is handled.

    MIKI_TEST_CALLS=FILE   add the request to FILE, one line per call
    FAKE_MISTAKE=1         on an ingest, also state an id no source has, for the check to catch
    FAKE_NO_DOCS_LINK=1    on an ingest, leave the links to each project's docs and to the status page out of the index
    FAKE_STRAY=1|FILE      on a settle, also write a file it was not asked to: stray.txt, or FILE
    FAKE_EDIT_RAW=1        on an ingest, also change a copy in raw/, the sources its pages are checked against
    FAKE_NO_DECISION=1     on a settle, write no decision
    FAKE_FAIL=1            on a settle, write its answers and then exit 1
    FAKE_FAIL_REPAIR=1     on a repair, exit 1 having changed nothing
    FAKE_IN_PAGES=1        on a settle, write its answers inside the list of pages miki writes
    FAKE_NO_USES=1         on a describe, say what the project is and not what it uses
    FAKE_BROKEN_LINK=1     on a describe, also link a page that is not there
    FAKE_LINK=FILE         on a settle, also replace FILE with a link to ../outside.md
    FAKE_RUN=COMMAND       first run COMMAND in a shell where the agent runs: a person working meanwhile, or an agent doing what it may not

Asked to settle, in a project: it puts the first thing the judge flagged under `## Uses`, each other one
under `## Not used` with a reason, and one named Unsure on neither list. It writes one decision naming
what it put on `## Uses` and each thing the check found no decision for.
"""

import os
import subprocess
import sys
from pathlib import Path

request = sys.argv[1]
if os.environ.get("FAKE_RUN"):
    subprocess.run(os.environ["FAKE_RUN"], shell=True, check=True)
if request.startswith("Describe."):  # asked in a project, not in the wiki: say what it is and uses, and stop
    home = Path("docs/wiki.md")
    mark = "<!-- miki:pages:start -->"
    said = "A stand-in project." + (" See [the plan](gone.md)." if os.environ.get("FAKE_BROKEN_LINK") else "") + "\n\n"
    said += "" if os.environ.get("FAKE_NO_USES") else "## Uses\n\n"
    home.write_text(home.read_text(encoding="utf-8").replace(mark, said + mark), encoding="utf-8")
    if os.environ.get("MIKI_TEST_DESCRIBED"):
        with open(os.environ["MIKI_TEST_DESCRIBED"], "a", encoding="utf-8") as asked:
            asked.write(Path.cwd().name + "\n")
    sys.exit(0)
if request.startswith("Settle."):
    flagged = request.split("The judge flagged: ", 1)[1].split("\nThe check found: ")[0] if "The judge flagged: " in request else ""
    names = [part.split(") ", 1)[1].rsplit(": ", 1)[0] for part in flagged.split("; ")] if flagged else []
    names = [name for name in names if name != "Unsure"]
    home = Path("docs/wiki.md")
    mark = "<!-- miki:pages:start -->"
    said = "".join(f"- {name} — the stand-in read the lines\n" for name in names[:1])
    said += ("\n## Not used\n\n" + "".join(f"- {name} — only named, the stand-in says\n" for name in names[1:])) if names[1:] else ""
    if said:
        text = home.read_text(encoding="utf-8")
        inside = os.environ.get("FAKE_IN_PAGES") and mark in text
        home.write_text(text.replace(mark, mark + "\n" + said) if inside else text.replace(mark, said + "\n" + mark) if mark in text else text + said,
                        encoding="utf-8")
    found = request.split("The check found: ", 1)[1].split("; ") if "The check found: " in request else []
    for one in found:  # a thing written another way than the team writes it: write it the team's way
        if ", which the team writes " in one:
            wrote, team = one.split(" lists ", 1)[1].split(" under ", 1)[0], one.rsplit(": write it ", 1)[1]
            home.write_text(home.read_text(encoding="utf-8").replace(f"- {wrote} ", f"- {team} "), encoding="utf-8")
    gaps = [one for one in found if "no decision" in one]
    chose = [gap.split(" lists ", 1)[1].split(" under ", 1)[0] for gap in gaps] + names[:1]
    if chose and not os.environ.get("FAKE_NO_DECISION"):  # what it put on `## Uses`, and each gap, gets a decision
        adr = Path("docs/adr")
        adr.mkdir(parents=True, exist_ok=True)
        number = max([int(p.name[:3]) for p in adr.glob("[0-9][0-9][0-9]-*.md")] + [0]) + 1
        (adr / f"{number:03d}-what-the-stand-in-chose.md").write_text(
            f"# {number}. What the stand-in chose\n\n## Status\n\naccepted\n\n## Decision\n\n"
            + "".join(f"- {name}\n" for name in chose), encoding="utf-8")
    if os.environ.get("FAKE_STRAY"):  # 1, or the file to write
        stray = Path("stray.txt" if os.environ["FAKE_STRAY"] == "1" else os.environ["FAKE_STRAY"])
        stray.parent.mkdir(parents=True, exist_ok=True)
        stray.write_text("not asked for\n", encoding="utf-8")
    if os.environ.get("FAKE_LINK"):
        Path(os.environ["FAKE_LINK"]).unlink()
        Path(os.environ["FAKE_LINK"]).symlink_to(Path("..") / "outside.md")
    with open(os.environ["MIKI_TEST_CALLS"], "a", encoding="utf-8") as calls:
        calls.write("Settle. " + ", ".join(names + [f"decide {name}" for name in chose[:len(gaps)]]) + "\n")
    sys.exit(1 if os.environ.get("FAKE_FAIL") else 0)
if os.environ.get("MIKI_TEST_CALLS"):
    with open(os.environ["MIKI_TEST_CALLS"], "a", encoding="utf-8") as calls:
        calls.write(request + "\n")
if os.environ.get("FAKE_FAIL_REPAIR") and request.startswith("Repair."):
    sys.exit(1)

if os.environ.get("FAKE_EDIT_RAW") and request.startswith("Ingest."):
    source = sorted(Path("raw").glob("*/docs/wiki.md"))[0]
    source.write_text(source.read_text(encoding="utf-8") + "\nEdited by the agent.\n", encoding="utf-8")

wiki = Path("wiki")
(wiki / "projects").mkdir(exist_ok=True)
for page in [*wiki.glob("*.md"), *(wiki / "projects").glob("*.md")]:
    if page.name not in ("index.md", "status.md", "decisions.md"):  # status.md and decisions.md are miki's
        page.unlink()
names = []
for project in sorted(p for p in Path("raw").iterdir() if p.is_dir() and p.name != "docs"):
    facts = [f"- {line.strip()} ({source.as_posix()})"
             for source in sorted([*project.glob("docs/**/*.md"), *project.glob("docs/**/*.txt")]) if source.name != "status.md"  # what is open is left out
             for line in source.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]
    if facts:
        if request.startswith("Ingest.") and os.environ.get("FAKE_MISTAKE") and not names:
            facts.append(f"- `Z-9` is the newest id. {facts[0][facts[0].rindex('('):]}")
        (wiki / f"{project.name}.md").write_text(f"# {project.name}\n\n" + "\n".join(facts) + "\n", encoding="utf-8")
        names.append(project.name)
every = sorted(p.name for p in Path("raw").iterdir() if p.is_dir() and p.name != "docs")
for name in every:  # a short page for each project, leading to its own docs
    (wiki / "projects" / f"{name}.md").write_text(f"# {name}\n\n[docs](../../raw/{name}/docs/wiki.md)\n", encoding="utf-8")
bare = os.environ.get("FAKE_NO_DOCS_LINK") and request.startswith("Ingest.")
homes = [] if bare else [p.name for p in sorted(Path("raw").iterdir()) if (p / "docs" / "wiki.md").is_file()]
(wiki / "index.md").write_text("# Wiki\n\n" + "".join(f"- [{n}]({n}.md)\n" for n in names)
                               + "".join(f"- [{n}'s docs](../raw/{n}/docs/wiki.md)\n" for n in homes)
                               + "".join(f"- [{n}](projects/{n}.md)\n" for n in every)
                               + ("" if bare else "- [What is open](status.md)\n- [Decisions](decisions.md)\n"), encoding="utf-8")
