"""Font families: the editor's font list, the sanitiser, and PDF / DOCX output."""

from __future__ import annotations

import html
import io
import re
import tempfile
import zipfile
import zlib
from pathlib import Path

import pytest
from django.test import override_settings

from templates_pro.core.compiler import compile_html, sanitize_html
from templates_pro.core.renderers import RenderInput, font_families, get_renderer
from templates_pro.core.renderers.typst_pdf import TypstPdfRenderer, tfont, tstr

SPAN = '<p>Plain <span style="font-family: {}">Styled</span></p>'


def typst_source(html: str) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        return TypstPdfRenderer().build_source(RenderInput(body_html=html), Path(tmp))


def pdf_fonts(html: str) -> set[str]:
    """Names of the fonts embedded in the PDF, with only the fonts every machine has."""
    pdf = TypstPdfRenderer(ignore_system_fonts=True).render(RenderInput(body_html=html))
    chunks = [pdf]
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf, flags=re.S):
        try:
            chunks.append(zlib.decompress(match.group(1)))
        except zlib.error:
            pass
    pattern = rb"/(?:BaseFont|FontName)\s*/(?:[A-Z]{6}\+)?([A-Za-z0-9]+)"
    return {name.decode() for chunk in chunks for name in re.findall(pattern, chunk)}


def docx_fonts(html: str) -> list[str]:
    data = get_renderer("docx").render(RenderInput(body_html=html))
    xml = zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml").decode()
    return re.findall(r"<w:rFonts[^>]*/>", xml)


@pytest.mark.parametrize("css, expected", [
    ('Arial, "Noto Sans", sans-serif', ["Arial", "Noto Sans", "sans-serif"]),
    ("'Times New Roman',SERIF", ["Times New Roman", "serif"]),
    ("  Source  Sans 3 , Arial, Arial", ["Source Sans 3", "Arial"]),
    ('x); #panic(); (, "a\\"b", url(x), ok-font', ["ok-font"]),
    ("", []),
    (None, []),
    (", ".join(f"Font{i}" for i in range(20)), [f"Font{i}" for i in range(8)]),
])
def test_font_families(css, expected):
    assert font_families(css) == expected


def test_sanitiser_keeps_font_family_as_written():
    style = 'font-family: Arial, "Noto Sans", sans-serif'
    cleaned = sanitize_html(f"<p><span style='{style}'>x</span></p>")
    assert cleaned == '<p><span style="font-family: Arial, &quot;Noto Sans&quot;, sans-serif">x</span></p>'
    assert sanitize_html(cleaned) == cleaned  # and a second save does not change it
    assert "font-family: Arial" in compile_html(cleaned).source


@pytest.mark.parametrize("value", [
    "url(https://evil.example/f.woff)", "expression(alert(1))", "Arial} body{display:none",
    "Arial\\, x", "<script>",
])
def test_sanitiser_drops_unsafe_font_family(value):
    assert "font-family" not in sanitize_html(f'<p><span style="font-family: {value}">x</span></p>')


def test_typst_font_list_is_string_literals_only():
    assert tfont('Arial, "Noto Sans", sans-serif') == 'tp-fonts("Arial", "Noto Sans")'
    assert tfont("Georgia, serif") == 'tp-fonts("Georgia", "Libertinus Serif")'
    assert tfont("monospace") == 'tp-fonts("DejaVu Sans Mono")'
    assert tfont("cursive") is None and tfont("") is None
    # Nothing a style attribute can hold becomes Typst code.
    for attack in ('"); #panic("x', "Arial); #read(\"/etc/passwd\"); (", "a\\", "]#panic()["):
        assert tfont(attack) is None
        src = typst_source(SPAN.format(attack.replace('"', "&quot;")))
        assert "panic" not in src.replace(tstr("Styled"), "") and "read(" not in src
        assert "font: tp-fonts" not in src


def test_typst_uses_the_font_then_the_fallbacks():
    src = typst_source(SPAN.format("&quot;Courier New&quot;, &quot;DejaVu Sans Mono&quot;, monospace"))
    assert '#text(font: tp-fonts("Courier New", "DejaVu Sans Mono"))[#"Styled"]' in src
    assert pdf_fonts("<p>Plain</p>") == {"NotoSans"}
    # A font Typst has is embedded; one it lacks falls back along the list, then to the theme.
    assert "LibertinusSerif" in pdf_fonts(SPAN.format("&quot;Libertinus Serif&quot;, serif"))
    assert "DejaVuSansMono" in pdf_fonts(SPAN.format("NoSuchFont, monospace"))
    assert pdf_fonts(SPAN.format("NoSuchFont")) == {"NotoSans"}
    # Hebrew in a font without Hebrew letters uses the theme's Hebrew font.
    hebrew = SPAN.format("&quot;DejaVu Sans Mono&quot;").replace("Styled", "שלום")
    assert "NotoSansHebrew" in pdf_fonts(hebrew)


def test_typst_theme_font_may_be_a_single_name():
    renderer = TypstPdfRenderer(ignore_system_fonts=True,
                                themes={"one": {"font": '"Noto Sans"'}})
    pdf = renderer.render(RenderInput(body_html=SPAN.format("monospace"), theme="one"))
    assert pdf.startswith(b"%PDF")


def test_docx_runs_get_the_first_real_font():
    html = ('<p><span style="font-family: &quot;Times New Roman&quot;, serif">a</span>'
            '<span style="font-family: sans-serif">b</span>'
            '<span style="font-family: cursive">c</span>'
            '<a href="https://example.com"><span style="font-family: Georgia, serif">d</span></a>'
            '<span style="font-family: Georgia"><code>e</code></span></p>')
    fonts = docx_fonts(html)
    assert fonts[0] == ('<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" '
                        'w:cs="Times New Roman" w:eastAsia="Times New Roman"/>')
    assert 'w:ascii="Arial"' in fonts[1]  # a generic family becomes a font Word has
    assert 'w:ascii="Georgia"' in fonts[2] and 'w:cs="Georgia"' in fonts[2]  # inside the link
    assert 'w:ascii="Courier New"' in fonts[3]  # code keeps its own font
    assert len(fonts) == 4  # "cursive" names no font: that run has none


def test_font_list_setting():
    from templates_pro.widgets import font_choices, parse_fonts

    defaults = font_choices()
    assert defaults[0] == {"label": "Arial",
                           "value": 'Arial, "Noto Sans", "Noto Sans Hebrew", sans-serif'}
    assert {"Noto Sans", "Libertinus Serif", "Courier New"} <= {f["label"] for f in defaults}
    choices, errors = parse_fonts([
        "Inter,  Arial , sans-serif",
        {"label": "Brand", "family": '"Source Sans 3", sans-serif'},
        "Arial; color: red", "url(x)", {"label": "No family"}, "O'Hara Sans, serif", "",
    ])
    assert choices == [{"label": "Inter", "value": "Inter, Arial , sans-serif"},
                       {"label": "Brand", "value": '"Source Sans 3", sans-serif'}]
    assert len(errors) == 5
    assert parse_fonts(None) == ([], []) and parse_fonts(()) == ([], [])
    for lone in ("Arial, sans-serif", {"label": "Brand", "family": "Arial"}):
        choices, errors = parse_fonts(lone)  # a value where a list belongs
        assert choices == [] and len(errors) == 1 and "must be a list" in errors[0]
    # Every default is stored as written and understood by both converters.
    for font in defaults:
        style = html.escape(f'font-family: {font["value"]}', quote=True)
        cleaned = sanitize_html(f'<span style="{style}">x</span>')
        assert "font-family" in cleaned, font
        assert tfont(font["value"]) and docx_fonts(f"<p>{cleaned}</p>"), font


@pytest.mark.django_db
def test_editor_config_and_system_check():
    from templates_pro.checks import check_templates_pro
    from templates_pro.widgets import editor_config

    assert editor_config()["fonts"][0]["label"] == "Arial"
    assert not [m for m in check_templates_pro() if m.id == "templates_pro.E005"]
    with override_settings(TEMPLATES_PRO={"FONTS": ["Inter, sans-serif", "bad; font"]}):
        assert editor_config()["fonts"] == [{"label": "Inter", "value": "Inter, sans-serif"}]
        problems = [m for m in check_templates_pro() if m.id == "templates_pro.E005"]
        assert len(problems) == 1 and "bad; font" in problems[0].msg
    with override_settings(TEMPLATES_PRO={"FONTS": []}):
        assert editor_config()["fonts"] == []
