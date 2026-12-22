#!/usr/bin/env python3
"""Show a wiki repo in the browser: python3 view.py WIKI [--no-browser] [--port N]

A project opens on its README, with its documents beside it. The wiki's own pages, and where a project's
documents disagree, are one click away. It only reads: nothing here writes, asks a model or uses the network,
and each page is read from disk when it is opened, so what miki last committed is what shows.

An address is the path of the file in the wiki repo, so the links in a document lead where its author meant.
"""

from __future__ import annotations

import html
import json
import mimetypes
import posixpath
import re
import subprocess
import sys
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

PORT = 8777
SHOWN = ("wiki", "raw")  # the folders of a wiki repo that people read
PROSE = (".md", ".markdown", ".rst")
SEEN_AS_IS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".svg", ".pdf", ".css", ".html", ".htm"}  # a browser shows these itself
READMES = ("README.md", "readme.md", "Readme.md", "README.rst", "docs/README.md", "docs/wiki.md")  # what a project opens on: the first it has
CSS = Path(__file__).resolve().with_name("view.css")
MOST = 60  # how many results a search shows
DEEP = 12  # how far lists and quotes may nest before the rest is shown as it is written
OWN_PAGE = "default-src 'none'; style-src 'self'; img-src 'self' data:; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
OTHERS_PAGE = "sandbox; default-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src data:"  # an html file: its look, never its scripts

# ---------------------------------------------------------------- markdown

FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})\s*([^`]*)$")
HEADING = re.compile(r"^ {0,3}(#{1,6})(?:\s+(.*?))?(?:\s+#+)?\s*$")
RULE = re.compile(r"^ {0,3}([-*_])(?:\s*\1){2,}\s*$")
ITEM = re.compile(r"^(\s*)([-*+]|\d{1,9}[.)])(\s+|$)(.*)$")
DASHES = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
QUOTE = re.compile(r"^ {0,3}>\s?")
DEFINED = re.compile(r"^ {0,3}\[([^\]^][^\]]*)\]:\s+<?(\S+?)>?(?:\s+[\"'(].*)?$")
WORDS = r"((?:[^\[\]]|\[[^\[\]]*\])*)"
PLACE = r"\(\s*(?:<([^<>]*)>|([^()\s]*(?:\([^()\s]*\)[^()\s]*)*))(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)"
IMAGE = re.compile(r"!\[([^\]]*)\]" + PLACE)
LINK = re.compile(r"(?<!!)\[" + WORDS + r"\]" + PLACE)
REFERENCE = re.compile(r"\[([^\[\]]+)\](?:\[([^\[\]]*)\])?")
BARE = re.compile(r"&lt;(https?://[^\s&]+(?:&amp;[^\s&]+)*)&gt;|(?<![\w\"'=/])(https?://[^\s<>\x00]*[^\s<>\x00.,;:!?)\]'\"*_])")
CITED = re.compile(r"(?<![\w/])raw/[^\s()\[\]`'\",;<>&\x00]+")  # a source, as a page of the wiki names it
SIMPLE = re.compile(r"&lt;(/?)(br|b|i|em|strong|sub|sup|kbd|details|summary|table|thead|tbody|tr|td|th)\s*/?&gt;", re.I)
LAYOUT = re.compile(r"&lt;/?(?:p|div|span|center|picture|source|a)(?:\s(?:(?!&gt;).)*)?&gt;", re.I)  # tags that only place things: left out
PICTURE = re.compile(r"&lt;img\s((?:(?!&gt;).)*)&gt;", re.I)


class Page:
    """One markdown document as HTML. `leads(place, image)` gives the address a link goes to, or None when it
    leads nowhere here. Everything is escaped first, so a document can show no script and no tag but a few."""

    def __init__(self, text: str, leads) -> None:
        self.leads, self.kept, self.anchors, self.headings, self.defined = leads, [], {}, [], {}
        lines = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n").expandtabs(4).split("\n")
        front = []
        if lines and lines[0].strip() == "---" and "---" in [line.strip() for line in lines[1:60]]:
            end = [line.strip() for line in lines].index("---", 1)
            front, lines = lines[1:end], lines[end + 1 :]
        lines = self.without_comments(lines)
        self.html = (f'<pre class="front">{html.escape(chr(10).join(front))}</pre>\n' if any(line.strip() for line in front) else "") + self.blocks(lines)

    def without_comments(self, lines: list[str]) -> list[str]:
        """Take out HTML comments and link definitions, but not those inside a block of code."""
        out, fence, inside = [], None, False
        for line in lines:
            opened = FENCE.match(line)
            if fence:
                fence = None if self.closes(line, fence) else fence
            elif inside:
                if "-->" not in line:
                    continue
                line, inside = line.split("-->", 1)[1], False
            elif opened:
                fence = opened.group(2)
            else:
                line = re.sub(r"<!--.*?-->", "", line) if "`" not in line else line
                if "<!--" in line and "`" not in line:
                    line, inside = line.split("<!--", 1)[0], True
                known = DEFINED.match(line)
                if known:
                    self.defined.setdefault(known.group(1).lower(), known.group(2))
                    continue
            out.append(line)
        return out

    @staticmethod
    def closes(line: str, fence: str) -> bool:
        bare = line.strip()
        return len(bare) >= len(fence) and set(bare) == {fence[0]}

    def blocks(self, lines: list[str], tight: bool = False, deep: int = 0) -> str:
        if deep > DEEP:
            return f"<pre>{html.escape(chr(10).join(lines))}</pre>"
        out, words, n = [], [], 0

        def paragraph() -> None:
            if words:
                said = self.inline("\n".join(words))
                out.append(said if tight else f"<p>{said}</p>")
                words.clear()

        while n < len(lines):
            line = lines[n]
            fence, heading, item = FENCE.match(line), HEADING.match(line), ITEM.match(line)
            if not line.strip():
                paragraph()
                n += 1
            elif fence:
                paragraph()
                end = next((k for k in range(n + 1, len(lines)) if self.closes(lines[k], fence.group(2))), len(lines))
                pad = len(fence.group(1))
                code = "\n".join(row[min(pad, len(row) - len(row.lstrip())) :] for row in lines[n + 1 : end])
                out.append(f"<pre><code>{html.escape(code)}</code></pre>")
                n = end + 1
            elif heading:
                paragraph()
                out.append(self.heading(len(heading.group(1)), heading.group(2) or ""))
                n += 1
            elif words and re.match(r"^ {0,3}(=+|-+)\s*$", line):
                level = 1 if "=" in line else 2
                said = " ".join(words)
                words.clear()
                out.append(self.heading(level, said))
                n += 1
            elif RULE.match(line):
                paragraph()
                out.append("<hr>")
                n += 1
            elif QUOTE.match(line):
                paragraph()
                end = n
                while end < len(lines) and (QUOTE.match(lines[end]) or (lines[end].strip() and end > n and not self.starts_block(lines[end]))):
                    end += 1
                out.append(f"<blockquote>{self.blocks([QUOTE.sub('', row, count=1) for row in lines[n:end]], deep=deep + 1)}</blockquote>")
                n = end
            elif "|" in line and n + 1 < len(lines) and "|" in lines[n + 1] and DASHES.match(lines[n + 1]):
                paragraph()
                end = n + 2
                while end < len(lines) and "|" in lines[end] and lines[end].strip():
                    end += 1
                out.append(self.table(lines[n], lines[n + 1], lines[n + 2 : end]))
                n = end
            elif item and (not words or item.group(4)) and not (words and item.group(2)[0].isdigit() and item.group(2)[:-1] != "1"):
                paragraph()
                said, n = self.items(lines, n, deep)
                out.append(said)
            elif not words and line.startswith("    "):
                end = n
                while end < len(lines) and (lines[end].startswith("    ") or not lines[end].strip()):
                    end += 1
                out.append(f"<pre><code>{html.escape(chr(10).join(row[4:] for row in lines[n:end]).rstrip())}</code></pre>")
                n = end
            else:
                words.append(line.lstrip())
                n += 1
        paragraph()
        return "\n".join(out)

    @staticmethod
    def starts_block(line: str) -> bool:
        return any(kind.match(line) for kind in (FENCE, HEADING, RULE, ITEM, QUOTE))

    def items(self, lines: list[str], n: int, deep: int) -> tuple[str, int]:
        """A list from line n on: each item's own lines, set back to the margin, are blocks again."""
        first = ITEM.match(lines[n])
        margin, numbered = len(first.group(1)), first.group(2)[0].isdigit()
        found, loose = [], False
        while n < len(lines):
            item = ITEM.match(lines[n])
            if not item or RULE.match(lines[n]) or item.group(2)[0].isdigit() != numbered or len(item.group(1)) >= margin + 2 + numbered or len(item.group(1)) < margin:
                break
            margin = len(item.group(1))
            gap = len(item.group(3)) if 1 <= len(item.group(3)) <= 4 else 1
            into = margin + len(item.group(2)) + gap
            own, n, fence, blank = [item.group(4)], n + 1, None, False
            opened = FENCE.match(item.group(4))
            fence = opened.group(2) if opened else None
            while n < len(lines):
                row = lines[n]
                indent = len(row) - len(row.lstrip())
                if not row.strip():
                    after = next((later for later in lines[n + 1 :] if later.strip()), "")
                    inner = len(after) - len(after.lstrip())
                    if inner < margin + 2 and not fence:
                        break
                    blank = True
                elif indent < min(into, margin + 2) and not fence and (blank or self.starts_block(row)):
                    break
                opened = FENCE.match(row)
                if fence:
                    fence = None if self.closes(row, fence) else fence
                elif opened:
                    fence = opened.group(2)
                own.append(row[min(into, indent) :])
                loose = loose or (not row.strip() and not fence)
                blank = blank and not row.strip()
                n += 1
            found.append(own)
            ahead = n
            while ahead < len(lines) and not lines[ahead].strip():
                ahead += 1
            following = ITEM.match(lines[ahead]) if ahead < len(lines) else None
            if ahead > n and following and margin <= len(following.group(1)) < margin + 2 and following.group(2)[0].isdigit() == numbered and not RULE.match(lines[ahead]):
                loose, n = True, ahead
        said = []
        for own in found:
            box = re.match(r"\[([ xX])\]\s+", own[0])
            if box:
                own[0] = own[0][box.end() :]
            tick = f'<input type="checkbox" disabled{" checked" if box.group(1) != " " else ""}> ' if box else ""
            said.append(f"<li{' class=task' if box else ''}>{tick}{self.blocks(own, tight=not loose, deep=deep + 1)}</li>")
        tag = "ol" if numbered else "ul"
        start = f' start="{int(first.group(2)[:-1])}"' if numbered and first.group(2)[:-1] != "1" else ""
        return f"<{tag}{start}>" + "\n".join(said) + f"</{tag}>", n

    def table(self, head: str, dashes: str, rows: list[str]) -> str:
        def cells(row: str) -> list[str]:
            row = row.strip()
            row = row[1:] if row.startswith("|") else row
            row = row[:-1] if row.endswith("|") and not row.endswith("\\|") else row
            return [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", row)]

        sides = ["center" if c.startswith(":") and c.endswith(":") else "right" if c.endswith(":") else "" for c in cells(dashes)]
        width = len(cells(head))

        def line(row: str, tag: str) -> str:
            given = (cells(row) + [""] * width)[:width]
            return "<tr>" + "".join(f"<{tag}{f' class={side}' if side else ''}>{self.inline(cell)}</{tag}>"
                                    for cell, side in zip(given, sides + [""] * width)) + "</tr>"  # fmt: skip

        return (f'<div class="wide"><table><thead>{line(head, "th")}</thead><tbody>' + "\n".join(line(row, "td") for row in rows) + "</tbody></table></div>")

    def heading(self, level: int, words: str) -> str:
        said = self.inline(words)
        plain = html.unescape(re.sub(r"<[^>]+>", "", said)).strip()
        name = re.sub(r"[^\w\- ]", "", plain.lower()).replace(" ", "-")  # the anchor GitHub gives it, so links to it work
        n = self.anchors.get(name, 0)
        self.anchors[name] = n + 1
        name = f"{name}-{n}" if n else name
        self.headings.append((level, plain, name))
        return f'<h{level} id="{html.escape(name)}">{said}</h{level}>'

    def keep(self, made: str) -> str:
        self.kept.append(made)
        return f"\x00{len(self.kept) - 1}\x00"

    def inline(self, text: str) -> str:
        """The words of one block. What is finished is kept aside, so nothing later reads it again."""
        text = re.sub(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)", lambda m: self.keep(self.code(m.group(2))), text, flags=re.S)
        text = re.sub(r"\\([!-/:-@\[-`{-~])", lambda m: self.keep(html.escape(m.group(1))), text)
        text = IMAGE.sub(lambda m: self.keep(self.image(m.group(2) or m.group(3) or "", m.group(1))), text)
        text = LINK.sub(lambda m: self.link(m.group(1), m.group(2) if m.group(2) is not None else m.group(3)), text)
        if self.defined:
            text = REFERENCE.sub(lambda m: self.link(m.group(1), self.defined[(m.group(2) or m.group(1)).lower()])
                                 if (m.group(2) or m.group(1)).lower() in self.defined else m.group(0), text)  # fmt: skip
        text = html.escape(text, quote=False)
        text = BARE.sub(lambda m: self.keep(self.anchor(m.group(1) or m.group(2), m.group(1) or m.group(2))), text)
        text = CITED.sub(self.cited, text)
        text = PICTURE.sub(self.picture, text)
        text = SIMPLE.sub(lambda m: self.keep(f"<{m.group(1)}{m.group(2).lower()}>"), text)
        text = LAYOUT.sub("", text)
        text = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", r"<strong>\1</strong>", text, flags=re.S)
        text = re.sub(r"(?<!\w)__(?=\S)(.+?)(?<=\S)__(?!\w)", r"<strong>\1</strong>", text, flags=re.S)
        text = re.sub(r"(?<![\w*])\*(?=[^\s*])(.+?)(?<=[^\s*])\*(?![\w*])", nested("em"), text, flags=re.S)
        text = re.sub(r"(?<!\w)_(?=[^\s_])(.+?)(?<=[^\s_])_(?!\w)", nested("em"), text, flags=re.S)
        text = re.sub(r"~~(?=\S)(.+?)(?<=\S)~~", nested("del"), text, flags=re.S)
        text = re.sub(r"(?: {2,}|(?<=\x00)\\|\\)\n", "<br>\n", text)
        return self.restored(text)

    def restored(self, text: str) -> str:
        while "\x00" in text:
            text = re.sub(r"\x00(\d+)\x00", lambda m: self.kept[int(m.group(1))], text)
        return text

    def code(self, words: str) -> str:
        words = words.replace("\n", " ")
        words = words[1:-1] if len(words) > 2 and words[0] == words[-1] == " " else words
        said, to = f"<code>{html.escape(words)}</code>", None
        if CITED.fullmatch(words):  # the wiki names a source in code font, too
            to = self.leads("/" + words, False)
        return f'<a href="{html.escape(to)}">{said}</a>' if to else said

    def anchor(self, address: str, words: str) -> str:
        return f'<a href="{address}" rel="noopener noreferrer">{words}</a>'

    def link(self, words: str, place: str) -> str:
        place = html.unescape(self.restored(place))
        to = self.leads(place, False)
        if to is None:
            return self.keep(f'<span class="gone" title="{html.escape(place)} is not in the wiki">') + words + self.keep("</span>")
        away = ' rel="noopener noreferrer"' if re.match(r"(?i)https?:", to) else ""
        return self.keep(f'<a href="{html.escape(to)}"{away}>') + words + self.keep("</a>")

    def image(self, place: str, words: str) -> str:
        to = self.leads(html.unescape(self.restored(place)), True)
        words = html.escape(html.unescape(re.sub(r"<[^>]+>", "", self.restored(words))))
        if to and to.startswith("https:"):  # reading a page fetches nothing from the web
            return f'<a href="{html.escape(to)}" rel="noopener noreferrer">{words or "picture"}</a>'
        return f'<img src="{html.escape(to)}" alt="{words}" loading="lazy">' if to else f'<span class="gone" title="This picture is not in the wiki">{words or "picture"}</span>'

    def picture(self, m: re.Match) -> str:
        given = dict(re.findall(r"(\w+)\s*=\s*[\"']([^\"']*)[\"']", self.restored(m.group(1))))
        return self.keep(self.image(given.get("src", ""), html.unescape(given.get("alt", ""))))

    def cited(self, m: re.Match) -> str:
        path = m.group(0).rstrip(".:")
        to = self.leads("/" + path, False)
        return self.keep(f'<a class="source" href="{html.escape(to)}">{path}</a>') + m.group(0)[len(path) :] if to else m.group(0)


def nested(tag: str):
    """Put a tag around some words, but not across the edge of a tag already there."""
    def put(m: re.Match) -> str:
        whole = all(m.group(1).count(f"<{one}>") == m.group(1).count(f"</{one}>") for one in ("strong", "em"))
        return f"<{tag}>{m.group(1)}</{tag}>" if whole else m.group(0)

    return put


# ---------------------------------------------------------------- the wiki repo


class Wiki:
    def __init__(self, main: Path) -> None:
        self.main, self.titles = main.resolve(), {}

    def find(self, rel: str) -> Path | None:
        """The file or folder a path names, when people may read it: in wiki/ or raw/, not hidden, and not a link
        that leads out of the wiki repo."""
        parts = [part for part in rel.split("/") if part]
        if not parts or parts[0] not in SHOWN or any(part.startswith(".") or "\\" in part or "\x00" in part for part in parts):
            return None
        try:
            path = self.main.joinpath(*parts)
            path.resolve(strict=True).relative_to(self.main / parts[0])
        except (OSError, ValueError, RuntimeError):
            return None
        return path

    def text(self, path: Path) -> str:
        return path.read_text(encoding="utf-8", errors="replace")

    def projects(self) -> list[str]:
        try:
            listed = json.loads(self.text(self.main / "miki.json"))["projects"]
        except (OSError, ValueError, KeyError, TypeError):
            return []
        return sorted((name for name in listed if self.find(f"raw/{name}")), key=str.lower)

    def files(self, rel: str) -> list[str]:
        top = self.find(rel)
        if top is None or not top.is_dir():
            return []
        return sorted((path.relative_to(self.main).as_posix() for path in top.rglob("*")
                       if path.is_file() and self.find(path.relative_to(self.main).as_posix())), key=str.lower)  # fmt: skip

    def readme(self, name: str) -> str | None:
        return next((f"raw/{name}/{one}" for one in READMES if self.is_file(f"raw/{name}/{one}")), None)

    def is_file(self, rel: str) -> bool:
        path = self.find(rel)
        return path is not None and path.is_file() and path.name in {p.name for p in path.parent.iterdir()}  # the case has to match

    def title(self, rel: str) -> str:
        """A document's own title: its first heading. Without one, its file name."""
        path = self.find(rel)
        name = posixpath.basename(rel)
        if path is None or not name.lower().endswith(PROSE):
            return name
        when = path.stat().st_mtime_ns
        if self.titles.get(rel, (None,))[0] != when:
            fence, said = None, name
            for line in self.text(path).splitlines()[:80]:
                opened = FENCE.match(line)
                heading = HEADING.match(line)
                if fence:
                    fence = None if Page.closes(line, fence) else fence
                elif opened:
                    fence = opened.group(2)
                elif heading and heading.group(2):
                    said = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading.group(2)).replace("`", "").replace("**", "").strip()
                    break
            self.titles[rel] = (when, said)
        return self.titles[rel][1]

    def leads(self, rel: str, place: str, image: bool = False) -> str | None:
        """Where a link in the document `rel` goes: an address on the web, a page here, or None when the wiki holds no such file."""
        place = place.strip()
        if place.startswith("#"):
            return place
        try:
            parts = urlsplit(place)
        except ValueError:
            return None
        if parts.scheme:
            return place if parts.scheme.lower() in (("https",) if image else ("http", "https", "mailto")) else None
        if parts.netloc or not parts.path:
            return None
        path = unquote(parts.path)
        home = "/".join(rel.split("/")[:2]) if rel.startswith("raw/") else ""
        if path.startswith("/"):
            target = path.strip("/") if path.startswith(("/raw/", "/wiki/")) else posixpath.join(home, path.strip("/"))
        else:
            target = posixpath.normpath(posixpath.join(posixpath.dirname(rel), path))
        found = self.find(target)
        if found is None or (home and not target.startswith(home) and not target.startswith("raw/") and path.startswith("/")):
            return None
        return address(target + ("/" if found.is_dir() else "")) + (f"#{quote(unquote(parts.fragment))}" if parts.fragment else "")

    def copied(self, name: str) -> str:
        done = subprocess.run(["git", "-C", str(self.main), "log", "-1", "--format=%cs", "--", f"raw/{name}"], capture_output=True, text=True)
        return done.stdout.strip()

    def compared(self, name: str) -> tuple[list[dict], bool] | None:
        """Where the project's documents disagree, as `miki compare` last left it, and whether that run finished."""
        path = self.main / "compared" / f"{name}.json"
        try:
            if path.is_symlink() or path.parent.is_symlink():
                return None
            record = json.loads(self.text(path))
            return [one for one in record["verdicts"] if one["disagree"]], bool(record["done"])
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def drift(self) -> tuple[list[dict], bool] | None:
        """What the projects decided differently, as `miki drift` last left it, and whether that run finished."""
        path = self.main / "drift.json"
        try:
            if path.is_symlink():
                return None
            record = json.loads(self.text(path))
            return [one for one in record["found"] if isinstance(one["sides"], list)], bool(record["done"])
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def search(self, asked: str) -> list[tuple[str, str]]:
        """Each document that has every word, those with the words in their title first, with the line that has most of them."""
        words, found = asked.lower().split(), []
        for rel in [*self.files("wiki"), *self.files("raw")]:
            if not words or not rel.lower().endswith(PROSE):
                continue
            text = self.text(self.find(rel))
            low, title = text.lower(), self.title(rel).lower()
            if all(word in low or word in rel.lower() for word in words):
                line = max(text.splitlines() or [""], key=lambda one: sum(word in one.lower() for word in words))
                found.append((-sum(word in title for word in words), rel.startswith("raw/"), -sum(low.count(word) for word in words), rel, line.strip()))
        return [(rel, line) for *_, rel, line in sorted(found)]


def plain(line: str) -> str:
    """A line of a document without its marks, for a search result."""
    line = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", line)
    line = re.sub(r"[`*]+|^\s*(?:[-+>#]+|\d+\.)\s+", "", line).replace("|", " ")
    line = " ".join(line.split())
    return line if len(line) <= 240 else line[:240].rsplit(" ", 1)[0] + " …"


def address(rel: str) -> str:
    return "/" + quote(rel)


# ---------------------------------------------------------------- the pages


class View:
    def __init__(self, wiki: Wiki) -> None:
        self.wiki = wiki

    def link(self, rel: str, words: str, here: str) -> str:
        now = ' aria-current="page"' if rel == here else ""
        return f'<li><a href="{address(rel)}"{now}>{html.escape(words)}</a></li>'

    def beside(self, rel: str, name: str | None) -> str:
        """What is beside the page: in a project, that project and nothing else; anywhere else, the wiki."""
        return self.of_project(rel, name) if name else self.of_wiki(rel)

    def of_wiki(self, rel: str) -> str:
        wiki = self.wiki
        out = ["<ul>", f'<li><a href="/"{" aria-current=page" if rel == "wiki/index.md" else ""}>Home</a></li>']
        out += [self.link(one, words, rel) for one, words in (("wiki/status.md", "What is open"), ("wiki/decisions.md", "Decisions")) if wiki.is_file(one)]
        kept = wiki.drift()
        if kept:
            out.append(f'<li><a href="/drift"{" aria-current=page" if rel == "drift" else ""}>Drift ({sum(bool(one["drift"]) for one in kept[0])})</a></li>')
        out.append("</ul><h2>Projects</h2><ul>" + "".join(f'<li><a href="{address(f"raw/{one}/")}">{html.escape(one)}</a></li>' for one in wiki.projects()) + "</ul>")
        topics = [one for one in wiki.files("wiki") if one.count("/") == 1 and one.endswith(".md") and one not in ("wiki/index.md", "wiki/status.md", "wiki/decisions.md")]
        out.append("<h2>Topics</h2><ul>" + "".join(self.link(one, wiki.title(one), rel) for one in topics) + "</ul>" if topics else "")
        return "".join(out)

    def of_project(self, rel: str, name: str) -> str:
        """The project's pages: the ones to start from, then those in no folder, then each folder, shut, with what
        is in it set in. The folder of the page being read is open."""
        wiki, top = self.wiki, f"raw/{name}/"
        readme = wiki.readme(name)
        first = [(readme, "README" if "readme" in readme.lower() else wiki.title(readme))] if readme else []
        first += [(one, words) for one, words in ((f"{top}docs/wiki.md", "Docs index"), (f"{top}docs/status.md", "What is open"), (f"wiki/projects/{name}.md", "What the wiki says"))
                  if one != readme and wiki.is_file(one)]  # fmt: skip
        out = ['<a class="back" href="/">← All projects</a>', f'<p class="project">{html.escape(name)}</p><ul>', *(self.link(one, words, rel) for one, words in first)]
        compared = wiki.compared(name)
        if compared:
            now = " aria-current=page" if rel == f"compared/{name}" else ""
            out.append(f'<li><a href="{address(f"compared/{name}")}"{now}>Disagreements ({len(compared[0])})</a></li>')
        taken, folders = {one for one, _ in first}, {}
        for one in wiki.files(top.rstrip("/")):
            if one not in taken and not one.startswith(f"{top}docs/adr/000"):  # 000 is the template, not a decision
                folder = posixpath.dirname(one[len(top) :])
                folders.setdefault("" if folder == "docs" else folder.removeprefix("docs/"), []).append(one)
        out += [self.link(one, wiki.title(one), rel) for one in folders.pop("", [])]
        out.append("</ul>" + ("<h2>Folders</h2>" if folders else ""))
        for folder, inside in sorted(folders.items(), key=lambda pair: (pair[0] != "adr", not pair[1][0].startswith(f"{top}docs/"), pair[0].lower())):
            links = "".join(self.link(one, wiki.title(one), rel) for one in inside)
            out.append(f"<details{' open' if rel in inside else ''}><summary>{html.escape(folder)} ({len(inside)})</summary><ul>{links}</ul></details>")
        return "".join(out)

    def whole(self, rel: str, title: str, body: str, name: str | None = None, asked: str = "", note: str = "") -> str:
        said = html.escape(title)
        return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{said} · {html.escape(self.wiki.main.name)}</title><link rel="stylesheet" href="/view.css"></head>
<body><header><a class="name" href="/">{html.escape(self.wiki.main.name)}</a>
<form action="/search" role="search"><input type="search" name="q" value="{html.escape(asked)}" placeholder="Search every document" aria-label="Search every document"></form></header>
<input type="checkbox" id="menu" aria-label="Show the list of pages"><label for="menu">{f"All {len(self.wiki.files(f'raw/{name}'))} documents in {html.escape(name)}" if name else "All projects and topics"}</label>
<nav aria-label="Pages">{self.beside(rel, name)}</nav>
<main>{f'<p class="note">{note}</p>' if note else ''}<article>{body}</article></main></body></html>"""

    def document(self, rel: str, at_home: bool = False) -> str:
        wiki, path = self.wiki, self.wiki.find(rel)
        parts = rel.split("/")
        name = parts[1] if parts[0] == "raw" and parts[1] in wiki.projects() else None
        if rel.startswith("wiki/projects/") and parts[-1][:-3] in wiki.projects():
            name = parts[-1][:-3]

        def leads(place: str, image: bool) -> str | None:
            to = wiki.leads(rel, place, image)
            one = re.fullmatch(r"/wiki/projects/([^/#]+)\.md", unquote(to or ""))
            return address(f"raw/{one.group(1)}/") if at_home and one and one.group(1) in wiki.projects() else to  # from the home page, a project opens on its README

        text = wiki.text(path)
        if not rel.lower().endswith(PROSE):
            body = f"<h1>{html.escape(parts[-1])}</h1><pre><code>{html.escape(text)}</code></pre>"
        elif rel.lower().endswith(".rst"):
            body = f'<pre class="plain">{html.escape(text)}</pre>'
        else:
            page = Page(text, leads)
            contents = [(level, words, anchor) for level, words, anchor in page.headings if level in (2, 3)]
            links = "".join(f'<li class="h{level}"><a href="#{quote(anchor)}">{html.escape(words)}</a></li>' for level, words, anchor in contents)
            body = (f'<details class="contents"><summary>On this page</summary><ul>{links}</ul></details>' if len(contents) > 3 else "") + page.html
        note = ""
        if parts[0] == "raw" and name:
            when = wiki.copied(name)
            note = f"{html.escape(name)} / {html.escape('/'.join(parts[2:]))}" + (f" · copied from the project {when}" if when else "")
        elif not at_home:
            note = f"Written by miki from the projects' documents · {html.escape(rel)}" if parts[0] == "wiki" else html.escape(rel)
        return self.whole(rel, wiki.title(rel), body, name, note=note)

    def folder(self, rel: str) -> str:
        """A folder a document links to: what is in it."""
        parts = rel.split("/")
        name = parts[1] if parts[0] == "raw" and len(parts) > 1 and parts[1] in self.wiki.projects() else None
        links = "".join(self.link(one, f"{self.wiki.title(one)} ({one[len(rel) + 1 :]})", "") for one in self.wiki.files(rel))
        return self.whole(rel, rel, f"<h1>{html.escape('/'.join(parts[2:]) or parts[-1])}</h1><ul>{links}</ul>", name)

    def disagreements(self, name: str) -> str | None:
        kept = self.wiki.compared(name)
        if kept is None:
            return None
        found, done = kept
        out = ["<h1>Where the documents disagree</h1>"]
        if not done:
            out.append("<p><strong>The last run did not finish,</strong> so there may be more. Run <code>miki compare</code> again.</p>")
        out.append("<p>Each one is two places in the project that cannot both be true. Settle it in the project: correct the one that is wrong, "
                   "or mark the decision that was replaced as superseded.</p>" if found else "<p>None found.</p>")  # fmt: skip
        for one in found:
            out.append(f"<h2>{html.escape(str(one['topic']))}</h2><p>{html.escape(str(one['why']))}</p>")
            for side in (one["a"], one["b"]):
                rel = f"raw/{name}/{side['file']}"
                where = f"{html.escape(side['file'])}, line {int(side['line'])}"
                where = f'<a href="{address(rel)}">{where}</a>' if self.wiki.is_file(rel) else where
                out.append(f"<blockquote><p>{html.escape(str(side['quote']))}</p><p class=\"where\">{where}</p></blockquote>")
        return self.whole(f"compared/{name}", f"{name}: disagreements", "".join(out), name)

    def drift(self) -> str | None:
        kept = self.wiki.drift()
        if kept is None:
            return None
        found, done = kept
        out = ["<h1>Where the projects differ</h1>"]
        if not done:
            out.append("<p><strong>The last run did not finish,</strong> so there may be more. Run <code>miki drift</code> again.</p>")
        parts = (
            ("Drift", "A project decided differently from the team, or from most projects where the team has not decided. Settle it in that project: "
                      "change its decision, or give the reason in one.", [one for one in found if one["drift"]]),
            ("Decided differently", "No team decision, and no answer most projects share. A decision in the team project settles it for all.",
             [one for one in found if not one["drift"] and one["answers"] > 1 and not one["excused"]]),
            ("Exceptions", "A project departs from the team's decision and has recorded why.", [one for one in found if not one["drift"] and one["excused"]]),
            ("Decided alike", "", [one for one in found if one["answers"] == 1]),
        )
        for heading, about, some in parts:
            if some:
                out.append(f"<h2>{heading} ({len(some)})</h2>" + (f"<p>{about}</p>" if about else ""))
            for one in some:
                against = {"standard": "the team's decision", "most": "most projects"}.get(one["by"], "")
                out.append(f"<h3>{html.escape(str(one['topic']))}</h3>" + (f"<p><strong>{html.escape(', '.join(map(str, one['drift'])))}</strong> against {against}.</p>" if one["drift"] else ""))
                for side in one["sides"]:
                    rel = f"raw/{side['project']}/{side['file']}"
                    where = f"{html.escape(str(side['project']))}, {html.escape(str(side['file']))}, line {int(side['line'])}"
                    where = f'<a href="{address(rel)}">{where}</a>' if self.wiki.is_file(rel) else where
                    out.append(f"<blockquote><p>{html.escape(str(side['decision']))}</p><p class=\"where\">{where}</p></blockquote>")
        if not found:
            out.append("<p>No question was answered by more than one project.</p>")
        return self.whole("drift", "Where the projects differ", "".join(out))

    def results(self, asked: str) -> str:
        found = self.wiki.search(asked)
        count = f"{len(found)} document{'s' if len(found) != 1 else ''}" + (f", the first {MOST} shown" if len(found) > MOST else "")
        rows = "".join(f'<li><a href="{address(rel)}">{html.escape(self.wiki.title(rel))}</a><span class="where">{html.escape(rel)}</span><p>{html.escape(plain(line))}</p></li>'
                       for rel, line in found[:MOST])  # fmt: skip
        return self.whole("search", f"Search: {asked}", f"<h1>Search</h1><p>{count} with “{html.escape(asked)}”</p><ul class=\"results\">{rows}</ul>", asked=asked)

    def missing(self) -> str:
        return self.whole("", "Not here", "<h1>Not here</h1><p>The wiki has no such page. It may have been renamed or removed in its project.</p>")


# ---------------------------------------------------------------- the server


def serve(wiki: Wiki, port: int) -> ThreadingHTTPServer:
    view = View(wiki)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.headers.get("Host", "") not in {f"{host}:{self.server.server_port}" for host in ("127.0.0.1", "localhost")}:
                return self.answer(403, b"This address is not the wiki's.", "text/plain; charset=utf-8")  # another site may not read it through a name of its own
            try:
                self.page()
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as why:  # one page that cannot be shown is one page, not the end of the server
                print(f"{self.path}: {type(why).__name__}: {why}", file=sys.stderr)
                self.answer(500, b"This page could not be shown. The terminal says why.", "text/plain; charset=utf-8")

        do_HEAD = do_GET

        def page(self) -> None:
            parts = urlsplit(self.path)
            rel = unquote(parts.path).lstrip("/")
            bare = rel.rstrip("/")
            if rel == "view.css":
                return self.answer(200, CSS.read_bytes(), "text/css; charset=utf-8")
            if rel == "search":
                return self.show(view.results(parse_qs(parts.query).get("q", [""])[0].strip()[:200]))
            if rel == "":
                return self.show(view.document("wiki/index.md", at_home=True)) if wiki.is_file("wiki/index.md") else self.show(
                    view.whole("wiki/index.md", wiki.main.name, "<h1>Projects</h1><p>The wiki has no pages of its own yet: <code>miki ingest</code> writes them. "
                                                                "Each project's documents are in the list.</p>"))  # fmt: skip
            if bare == "drift":
                said = view.drift()
                return self.show(said) if said else self.show(view.missing(), 404)
            if bare.startswith("compared/"):
                name = bare.removeprefix("compared/")
                said = view.disagreements(name) if name in wiki.projects() else None
                return self.show(said) if said else self.show(view.missing(), 404)
            path = wiki.find(bare)
            if path is None:
                return self.show(view.missing(), 404)
            if path.is_dir():
                name = bare.removeprefix("raw/")
                if not rel.endswith("/"):  # links in a page are read from its folder, so a folder's address ends in /
                    return self.go(address(bare + "/"))
                readme = wiki.readme(name) if bare.startswith("raw/") and name in wiki.projects() else None
                return self.go(address(readme)) if readme else self.show(view.folder(bare))
            kind = path.suffix.lower()
            if kind in SEEN_AS_IS or (b"\x00" in path.read_bytes()[:8000]):
                known = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
                rules = "default-src 'none'; object-src 'self'; plugin-types application/pdf" if kind == ".pdf" else OTHERS_PAGE
                return self.answer(200, path.read_bytes(), known + ("; charset=utf-8" if known.startswith("text/") else ""), rules)
            return self.show(view.document(bare))

        def show(self, page: str, code: int = 200) -> None:
            self.answer(code, page.encode("utf-8", "replace"), "text/html; charset=utf-8")

        def go(self, to: str) -> None:
            self.answer(302, b"", "text/plain", more={"Location": to})

        def answer(self, code: int, body: bytes, kind: str, rules: str = OWN_PAGE, more: dict | None = None) -> None:
            self.send_response(code)
            for key, value in {"Content-Type": kind, "Content-Length": str(len(body)), "Content-Security-Policy": rules, "X-Content-Type-Options": "nosniff",
                               "Referrer-Policy": "no-referrer", "Cache-Control": "no-store", "X-Miki-Wiki": quote(str(wiki.main)), **(more or {})}.items():  # fmt: skip
                self.send_header(key, value)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def log_message(self, *_) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)  # this machine only
    server.daemon_threads = True
    return server


def running(main: Path, port: int) -> bool:
    """Whether this wiki is already open at the port."""
    try:
        asked = urllib.request.Request(f"http://127.0.0.1:{port}/view.css", method="HEAD")
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(asked, timeout=2) as said:
            return said.headers.get("X-Miki-Wiki") == quote(str(main.resolve()))
    except (OSError, ValueError):
        return False


def main(argv: list[str]) -> int:
    look, port = "--no-browser" not in argv, PORT
    argv = [one for one in argv if one != "--no-browser"]
    if "--port" in argv[:-1]:
        at = argv.index("--port")
        port = int(argv[at + 1]) if argv[at + 1].isdigit() and int(argv[at + 1]) < 65536 else -1
        argv = argv[:at] + argv[at + 2 :]
    if len(argv) != 1 or port < 0 or not (Path(argv[0]) / "miki.json").is_file():
        print(__doc__)
        return 2
    wiki = Wiki(Path(argv[0]))
    if port and running(wiki.main, port):
        print(f"{wiki.main.name} is already open: http://127.0.0.1:{port}/")
        if look:
            webbrowser.open(f"http://127.0.0.1:{port}/")
        return 0
    try:
        server = serve(wiki, port)
    except OSError:
        server = serve(wiki, 0)  # something else has the port: any that is free
    at = f"http://127.0.0.1:{server.server_port}/"
    print(f"{wiki.main.name} is open: {at}\nPress Ctrl+C to stop.", flush=True)
    if look:
        webbrowser.open(at)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
