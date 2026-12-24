"""Editor ⇄ compiler contract.

tests/fixtures/editor_roundtrip/ holds the demo samples after a round trip
through the real TipTap editor schema (frontend/scripts/contract.mjs, run
with ``npm run contract``). If the editor's HTML output and the compiler ever
drift apart, these tests fail.

The email signatures of tests/fixtures/signatures/ (HTML written in the editor's
source mode) must come back unchanged from the editor and from the sanitiser.
"""

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

from templates_pro.core.compiler import compile_html, sanitize_html

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "example" / "demo" / "samples"
FIXTURES = Path(__file__).parent / "fixtures" / "editor_roundtrip"
SIGNATURES = Path(__file__).parent / "fixtures" / "signatures"
CASES = sorted(p for p in FIXTURES.glob("*.html") if not p.name.startswith("signatures--"))
SIGNATURE_CASES = sorted(SIGNATURES.glob("*.html"))


def _text(source: str) -> str:
    return re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", source))


@pytest.mark.skipif(not CASES, reason="run `npm run contract` in frontend/ first")
@pytest.mark.parametrize("fixture", CASES, ids=lambda p: p.stem)
def test_roundtrip_compiles_identically(fixture):
    kind, name = fixture.name.split("--", 1)
    original = compile_html((SAMPLES / kind / name).read_text(encoding="utf-8"))
    roundtrip = compile_html(fixture.read_text(encoding="utf-8"))
    assert roundtrip.ok, roundtrip.errors
    assert original.ok, original.errors
    assert roundtrip.variables == original.variables
    assert roundtrip.blocks == original.blocks
    assert roundtrip.constants == original.constants
    assert roundtrip.dynamic == original.dynamic
    assert _text(roundtrip.source) == _text(original.source)
    # Repeat/condition structure survives.
    for tag in ("{% for ", "{% if ", '{% include "block:', 'dir="rtl"', 'dir="ltr"'):
        assert roundtrip.source.count(tag) == original.source.count(tag)


# -- email signatures -------------------------------------------------------------------

_BLOCK = {"table", "tbody", "thead", "tfoot", "tr", "td", "th", "div", "p", "ul", "ol", "li",
          "h1", "h2", "h3", "h4", "blockquote", "br"}


def _style(value: str) -> str:
    decls = []
    for decl in value.split(";"):
        if ":" in decl:
            prop, val = decl.split(":", 1)
            decls.append(f"{prop.strip().lower()}: {' '.join(val.split())}")
    return "; ".join(sorted(decls))


class _Tokens(HTMLParser):
    """HTML as a list of tokens, the same whatever the attribute order, the spacing in
    ``style``, and the whitespace between blocks (where it does not show)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tokens = []

    def _attrs(self, attrs):
        out = []
        for name, value in attrs:
            value = value or ""
            if name == "style":
                value = _style(value)
            out.append((name, value))
        return tuple(sorted(out))

    def handle_starttag(self, tag, attrs):
        self.tokens.append(("start", tag, self._attrs(attrs)))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        self.tokens.append(("end", tag))

    def handle_data(self, data):
        self.tokens.append(("text", re.sub(r"[ \t\r\n\f]+", " ", data)))


def normalized(html: str) -> list:
    parser = _Tokens()
    parser.feed(html)
    parser.close()
    tokens = parser.tokens
    out = []
    for i, tok in enumerate(tokens):
        if tok[0] == "text" and not tok[1].strip():
            near = [t for t in (tokens[i - 1] if i else None,
                                tokens[i + 1] if i + 1 < len(tokens) else None) if t]
            if not near or any(t[0] in ("start", "end") and t[1] in _BLOCK for t in near):
                continue
        out.append(tok)
    return out


@pytest.mark.parametrize("source", SIGNATURE_CASES, ids=lambda p: p.stem)
def test_signature_survives_the_editor(source):
    """source → TipTap (setContent) → getHTML() gives the HTML that was written."""
    fixture = FIXTURES / f"signatures--{source.name}"
    if not fixture.exists():
        pytest.skip("run `npm run contract` in frontend/ first")
    assert normalized(fixture.read_text(encoding="utf-8")) == normalized(
        source.read_text(encoding="utf-8"))


@pytest.mark.parametrize("source", SIGNATURE_CASES, ids=lambda p: p.stem)
def test_signature_survives_the_sanitiser(source):
    """What the form saves (sanitize_html) is the HTML that was written."""
    html = source.read_text(encoding="utf-8")
    assert normalized(sanitize_html(html)) == normalized(html)
    result = compile_html(html)
    assert result.ok, result.errors
