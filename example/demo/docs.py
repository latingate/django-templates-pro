"""The demo's documentation browser: every Markdown file of the repository, in reading order.

``SECTIONS`` fixes the order. A ``.md`` file that is not listed there still
appears, under "More", so new files never need registering. ``search`` looks
for words in all of them.
"""

from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass
from pathlib import Path

from django.urls import reverse
from django.utils.html import escape
from django.utils.safestring import SafeString, mark_safe

from . import markdown
from .markdown import Markdown

# A demo copied by `python -m templates_pro.demo` keeps the Markdown files in its _docs/ folder.
_COPY = Path(__file__).resolve().parents[1] / "_docs"
REPO = _COPY if _COPY.is_dir() else Path(__file__).resolve().parents[2]

#: Links to this prefix are links to repository files (README.md uses them, for PyPI).
GITHUB = "https://github.com/latingate/django-templates-pro/blob/master/"

#: The pages link to the running demo at runserver's default address, which also works when
#: they are read on GitHub. This viewer points such links at the address it is served from.
LOCAL = "http://127.0.0.1:8000/"

#: Where Markdown files are looked for (never node_modules, virtualenvs or build output).
SEARCH = ("*.md", "docs/**/*.md", "example/*.md", "frontend/*.md")

SECTIONS: list[tuple[str, list[str]]] = [
    ("Start here", [
        "README.md",
        "SETUP.md",
        "docs/installation.md",
        "docs/quickstart.md",
        "docs/samples.md",
        "example/README.md",
    ]),
    ("Writing templates", [
        "docs/concepts.md",
        "docs/editor.md",
        "docs/formatting.md",
        "docs/admin.md",
    ]),
    ("Integrating in your project", [
        "docs/template-types.md",
        "docs/rendering.md",
        "docs/settings.md",
        "docs/security.md",
        "docs/html-contract.md",
        "docs/tutorial-file-pages.md",
    ]),
    ("Running it", [
        "docs/commands.md",
        "docs/operations.md",
        "docs/troubleshooting.md",
    ]),
    ("Working on the package", [
        "docs/development.md",
        "docs/releasing.md",
        "frontend/README.md",
        "docs/editor-extensions.md",
        "CHANGELOG.md",
        "CLAUDE.md",
        "docs/index.md",
    ]),
]


@dataclass
class Doc:
    path: str  # repository-relative, with forward slashes
    slug: str
    title: str
    section: str

    @property
    def url(self) -> str:
        return reverse("docs_page", args=[self.slug])


def _slug(path: str) -> str:
    name = path[:-3].lower()
    if name.startswith("docs/"):
        name = name[5:]
    return name.replace("/", "-").replace("_", "-").replace(".", "-")


def _title(path: str) -> str:
    try:
        with (REPO / path).open(encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("# "):
                    return line[2:].strip()
    except OSError:
        pass
    return path


def catalogue() -> list[Doc]:
    """All Markdown files, ordered by ``SECTIONS`` and then alphabetically."""
    found = sorted({p.relative_to(REPO).as_posix() for pattern in SEARCH for p in REPO.glob(pattern)
                    if p.is_file()})
    docs, seen = [], set()
    for section, paths in SECTIONS:
        for path in paths:
            if path in found:
                docs.append(Doc(path, _slug(path), _title(path), section))
                seen.add(path)
    docs += [Doc(p, _slug(p), _title(p), "More") for p in found if p not in seen]
    return docs


def sections(docs: list[Doc]) -> list[tuple[str, list[Doc]]]:
    grouped: dict[str, list[Doc]] = {}
    for doc in docs:
        grouped.setdefault(doc.section, []).append(doc)
    return list(grouped.items())


def render(doc: Doc, docs: list[Doc]) -> tuple[str, list[tuple[int, str, str]]]:
    """Return (html, table of contents). Links between ``.md`` files point at this viewer."""
    by_path = {d.path: d for d in docs}

    def resolve(target: str) -> str | None:
        if target.startswith(LOCAL):
            return "/" + target[len(LOCAL):]
        on_github = target.startswith(GITHUB)
        if not on_github and (target.startswith("#") or "://" in target or target.startswith("mailto:")):
            return target
        path, _, anchor = target.removeprefix(GITHUB).partition("#")
        full = path if on_github else posixpath.normpath(posixpath.join(posixpath.dirname(doc.path), path))
        other = by_path.get(full)
        if other is None:
            return target if on_github else None
        return other.url + (f"#{anchor}" if anchor else "")

    md = Markdown(resolve_link=resolve)
    body = md.convert((REPO / doc.path).read_text(encoding="utf-8"))
    return body, md.toc


# -- search ------------------------------------------------------------------

#: Longest query and most words looked at, most results shown, and the length of a snippet.
MAX_QUERY, MAX_WORDS, MAX_HITS, SNIPPET = 100, 8, 40, 220


@dataclass
class Hit:
    doc: Doc
    heading: str  # title of the matching part of the page ("" above the first heading)
    url: str  # the page, at that heading
    snippet: SafeString  # a line of the part, with the words in <mark>
    score: int


def search(query: str, docs: list[Doc]) -> list[Hit]:
    """Find the parts of the pages (a heading and the text under it) that hold every word.

    Words match anywhere, in any letter case, also inside longer words and inside code.
    Matches in a page title or a heading count more than matches in the text, and so does
    a line that holds all the words.
    """
    words = list(dict.fromkeys(query[:MAX_QUERY].lower().split()))[:MAX_WORDS]
    if not words:
        return []
    hits: list[Hit] = []
    for doc in docs:
        try:
            source = (REPO / doc.path).read_text(encoding="utf-8")
        except OSError:
            continue
        doc_title = doc.title.lower()
        for anchor, heading, lines in markdown.sections(source):
            title, text = heading.lower(), "\n".join(lines).lower()
            if not all(word in title or word in text for word in words):
                continue
            score = sum(10 * (word in doc_title) + 5 * title.count(word) + min(text.count(word), 5)
                        for word in words)
            best = _best_line(lines, words)
            if len(words) > 1 and all(word in best.lower() for word in words):
                score += 8
            url = doc.url + (f"#{anchor}" if anchor else "")
            hits.append(Hit(doc, heading, url, _snippet(best or _first_line(lines), words), score))
    hits.sort(key=lambda hit: -hit.score)  # stable: equal scores stay in reading order
    return hits[:MAX_HITS]


def _best_line(lines: list[str], words: list[str]) -> str:
    """The line that holds the most of the words (the first such line), or ``""``."""
    best, most = "", 0
    for line in lines:
        low = line.lower()
        found = sum(word in low for word in words)
        if found > most:
            best, most = line, found
    return best


def _first_line(lines: list[str]) -> str:
    """How a part starts, for a match that is in its heading only."""
    return next((ln for ln in lines if ln.strip() and not ln.lstrip().startswith(("```", "~~~"))),
                "")


def _snippet(line: str, words: list[str]) -> SafeString:
    """A line as text, cut around the first of the words, with the words in ``<mark>``."""
    text = re.sub(r"^\s*(?:[-*+>]|\d+[.)]|#{1,6})\s+", "", line)  # list, quote, heading marks
    text = markdown.plain(text.replace("|", " "))
    text = " ".join(text.replace("`", "").replace("**", "").split())  # marks left half open
    low = text.lower()
    first = min((low.find(word) for word in words if word in low), default=0)
    start = max(0, first - SNIPPET // 3)
    if start:
        start = text.rfind(" ", 0, start) + 1
    cut = text[start:start + SNIPPET]
    if start + SNIPPET < len(text):
        cut = cut.rsplit(" ", 1)[0] + " …"
    if start:
        cut = "… " + cut
    pattern = "|".join(re.escape(escape(word)) for word in sorted(words, key=len, reverse=True))
    return mark_safe(re.sub(f"({pattern})", r"<mark>\1</mark>", escape(cut), flags=re.I))
