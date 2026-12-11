"""The demo's documentation browser: its Markdown converter and the order of the pages."""

from __future__ import annotations

import importlib.util
import posixpath
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
DEMO = REPO / "example" / "demo"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"demo_docs_{name}", DEMO / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


markdown = _load("markdown")


def convert(text: str, **kwargs) -> str:
    return markdown.Markdown(**kwargs).convert(text)


def test_headings_get_github_anchors():
    md = markdown.Markdown()
    out = md.convert("# Title\n\n## Text direction (RTL)\n\n## build_context\n\n## Text direction (RTL)\n")
    assert '<h2 id="text-direction-rtl">' in out
    assert '<h2 id="build_context">' in out
    assert '<h2 id="text-direction-rtl-1">' in out  # duplicates are numbered
    assert md.toc[1] == (2, "text-direction-rtl", "Text direction (RTL)")


def test_text_is_escaped_and_code_is_literal():
    out = convert("Use `{{ form.media }}` in `<head>`, not <script>alert(1)</script>.\n")
    assert "<code>{{ form.media }}</code>" in out and "<code>&lt;head&gt;</code>" in out
    assert "<script>" not in out and "&lt;script&gt;" in out
    out = convert("```html\n<b>**not bold**</b>\n```\n")
    assert '<pre><code class="language-html">&lt;b&gt;**not bold**&lt;/b&gt;</code></pre>' in out


def test_inline_marks_leave_identifiers_alone():
    out = convert("**Bold**, *italic* and templates_pro_validate or a_b_c stay as they are.\n")
    assert "<strong>Bold</strong>" in out and "<em>italic</em>" in out
    assert "templates_pro_validate" in out and "<em>" not in out.split("italic</em>")[1]


def test_lists_nest_and_hold_code_blocks():
    out = convert("1. First\n2. Second:\n   - inner\n     wrapped\n\n   ```bash\n   run me\n   ```\n3. Third\n")
    assert out.count("<ol>") == 1 and "<ul>\n<li>inner wrapped</li>\n</ul>" in out
    assert '<pre><code class="language-bash">run me</code></pre>' in out
    assert out.index("run me") < out.index("Third")


def test_tables_keep_pipes_inside_code():
    out = convert("| Key | Value |\n|---|---|\n| `a|b` | **x** |\n| only one |\n")
    assert "<th>Key</th><th>Value</th>" in out
    assert "<td><code>a|b</code></td><td><strong>x</strong></td>" in out
    assert "<td>only one</td><td></td>" in out


def test_links_are_resolved_or_dropped():
    def resolve(target):
        if ":" in target:
            return target  # absolute: left to the converter's scheme check
        return {"other.md": "/docs/other/"}.get(target)  # None = not a page of the viewer

    out = convert("[a](other.md) [b](missing.md) [c](https://example.com) [d](javascript:alert)\n",
                  resolve_link=resolve)
    assert '<a href="/docs/other/">a</a>' in out
    assert '<a href="https://example.com" target="_blank" rel="noopener noreferrer">c</a>' in out
    assert out.count("<a ") == 2  # b (unknown page) and d (unsafe scheme) are plain text
    assert "javascript" not in out and "missing.md" not in out


def test_every_doc_is_listed_and_its_links_resolve():
    """docs/index.md and the viewer's SECTIONS must cover every page, and links must work."""
    django = pytest.importorskip("django")
    assert django
    docs_module = _load_docs()
    docs = docs_module.catalogue()
    paths = {d.path for d in docs}
    assert len({d.slug for d in docs}) == len(docs)
    assert not [d.path for d in docs if d.section == "More"], "add new pages to SECTIONS in demo/docs.py"
    index = (REPO / "docs" / "index.md").read_text(encoding="utf-8")
    for doc in docs:
        if doc.path.startswith("docs/") and doc.path != "docs/index.md":
            assert f"({doc.path[5:]})" in index, f"{doc.path} is missing from docs/index.md"
    anchors = {}
    for doc in docs:
        md = markdown.Markdown()
        md.convert((REPO / doc.path).read_text(encoding="utf-8"))
        anchors[doc.path] = {anchor for _, anchor, _ in md.toc}
    for doc in docs:
        source = re.sub(r"```.*?```", "", (REPO / doc.path).read_text(encoding="utf-8"), flags=re.S)
        for target in re.findall(r"\]\(([^)\s]+)\)", source):
            on_github = target.startswith(docs_module.GITHUB)
            if target.startswith(("http", "mailto:")) and not on_github:
                continue
            path, _, anchor = target.removeprefix(docs_module.GITHUB).partition("#")
            if on_github:
                full = path
            else:
                full = posixpath.normpath(posixpath.join(posixpath.dirname(doc.path), path)) if path else doc.path
            assert full in paths, f"{doc.path}: link to {target} leaves the documentation"
            assert not anchor or anchor in anchors[full], f"{doc.path}: no heading for {target}"


def test_links_to_the_demo_follow_its_address(monkeypatch):
    """A link to http://127.0.0.1:8000/... becomes site-relative, so any port works."""
    pytest.importorskip("django")
    docs_module = _load_docs()
    monkeypatch.setattr(docs_module, "reverse", lambda name, args: f"/docs/{args[0]}/")
    docs = docs_module.catalogue()
    tutorial = next(d for d in docs if d.path == "docs/tutorial-file-pages.md")
    body, _toc = docs_module.render(tutorial, docs)
    assert '<a href="/pages/edit/">/pages/edit/</a>' in body
    assert '<a href="/pages/view/?page_slug=about">/pages/view/?page_slug=about</a>' in body
    assert 'href="http://127.0.0.1:8000' not in body
    assert '<a href="/docs/rendering/#the-services-api">rendering.md</a>' in body


@pytest.fixture
def docs_module(monkeypatch):
    pytest.importorskip("django")
    module = _load_docs()
    monkeypatch.setattr(module, "reverse", lambda name, args: f"/docs/{args[0]}/")
    return module


def test_sections_have_the_anchors_of_the_converted_page(docs_module):
    """Search results link to page#anchor: the anchors must be the ones the page gets."""
    source = "\n".join(["intro", "", "# One", "text", "", "```", "# not a heading", "```",
                        "## Two `x`", "", "## Two `x`", "last", ""])
    parts = markdown.sections(source)
    assert [(anchor, title) for anchor, title, _ in parts] == [
        ("", ""), ("one", "One"), ("two-x", "Two x"), ("two-x-1", "Two x")]
    assert parts[0][2][0] == "intro" and "# not a heading" in parts[1][2] and "last" in parts[3][2]
    for doc in docs_module.catalogue():
        text = (REPO / doc.path).read_text(encoding="utf-8")
        md = markdown.Markdown()
        md.convert(text)
        assert [a for a, _, _ in markdown.sections(text)][1:] == [a for _, a, _ in md.toc], doc.path


def test_search_ranks_and_links(docs_module, tmp_path, monkeypatch):
    """Every word must be in the part; titles and headings count more than text."""
    (tmp_path / "fonts.md").write_text("\n".join([
        "# Fonts", "", "Intro about typefaces.", "",
        "## Font paths", "", "- Set `TYPST_FONT_PATHS` to a **folder**.", "",
        "## Other", "", "A font is mentioned here once, and paths in a later line.", "paths", "",
        "## Items", "", "`undo redo needleItem bold", "italic` and **more", "text**", "",
    ]), encoding="utf-8")
    (tmp_path / "other.md").write_text("\n".join([
        "# Settings", "", "| `TYPST_FONT_PATHS` | `[]` | extra font folders |", "",
        "## Code", "", "```python", "# font: not a heading", "```", "",
    ]), encoding="utf-8")
    monkeypatch.setattr(docs_module, "REPO", tmp_path)
    docs = [docs_module.Doc("fonts.md", "fonts", "Fonts", "A"),
            docs_module.Doc("other.md", "other", "Settings", "A"),
            docs_module.Doc("missing.md", "missing", "Missing", "A")]  # unreadable: skipped

    hits = docs_module.search("  FONT   paths ", docs)
    assert [hit.url for hit in hits] == [
        "/docs/fonts/#font-paths", "/docs/fonts/#other", "/docs/other/#settings"]
    assert [hit.heading for hit in hits] == ["Font paths", "Other", "Settings"]
    # the line that holds all the words, as text: no list mark, code ticks or emphasis marks
    assert hits[0].snippet == "Set TYPST_<mark>FONT</mark>_<mark>PATHS</mark> to a folder."
    assert hits[2].snippet == ("TYPST_<mark>FONT</mark>_<mark>PATHS</mark> [] extra "
                               "<mark>font</mark> folders")
    # a word in the page title lifts every part of that page; code is searched too
    assert [hit.url for hit in docs_module.search("font", docs)] == [
        "/docs/fonts/#font-paths", "/docs/fonts/#fonts", "/docs/fonts/#other",
        "/docs/other/#settings", "/docs/other/#code"]
    # a match in the heading only still shows how the part starts
    assert docs_module.search("other", docs)[0].snippet.startswith("A font is mentioned")
    assert docs_module.search("font zzz", docs) == []
    assert docs_module.search("", docs) == [] and docs_module.search("   ", docs) == []
    # a code span or emphasis that continues on the next line leaves no mark behind
    assert docs_module.search("needleitem", docs)[0].snippet == (
        "undo redo <mark>needleItem</mark> bold")
    assert docs_module.search("italic", docs)[0].snippet == "<mark>italic</mark> and more"
    # long lines are cut around the word
    (tmp_path / "long.md").write_text("# Long\n\n" + "word " * 200 + "needle " + "word " * 200,
                                      encoding="utf-8")
    long_doc = docs_module.Doc("long.md", "long", "Long", "A")
    snippet = docs_module.search("needle", [long_doc])[0].snippet
    assert "<mark>needle</mark>" in snippet and snippet.startswith("… ") and snippet.endswith(" …")
    assert len(snippet) < docs_module.SNIPPET + 40


def test_search_in_the_real_pages(docs_module):
    docs = docs_module.catalogue()
    hits = docs_module.search("render_body", docs)
    assert hits[0].url.startswith("/docs/rendering/#render_body")
    assert "<mark>render_body</mark>" in hits[0].snippet
    assert {"docs/tutorial-file-pages.md", "CHANGELOG.md"} <= {hit.doc.path for hit in hits}
    assert "/docs/settings/#settings-reference" in [
        hit.url for hit in docs_module.search("typst_font_paths", docs)]
    assert len(docs_module.search("the", docs)) == docs_module.MAX_HITS
    assert docs_module.search("no-such-word-anywhere-zzz", docs) == []


def test_search_snippets_are_escaped(docs_module):
    docs = docs_module.catalogue()
    hits = docs_module.search("<script>", docs)
    assert hits and all("<script" not in hit.snippet for hit in hits)
    assert any("<mark>&lt;script&gt;</mark>" in hit.snippet for hit in hits)
    for query in ('"quoted"', "a&b", "(.*)+", "\\", "<mark>", "&lt;"):
        for hit in docs_module.search(query, docs):
            assert not re.search(r"<(?!/?mark>)", hit.snippet), (query, hit.snippet)


def _load_docs():
    """Import example/demo/docs.py without installing the demo app."""
    package = type(sys)("demo_docs_pkg")
    package.__path__ = [str(DEMO)]
    sys.modules["demo_docs_pkg"] = package
    sys.modules["demo_docs_pkg.markdown"] = markdown
    spec = importlib.util.spec_from_file_location("demo_docs_pkg.docs", DEMO / "docs.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module
