"""The demo's ``pages`` app: the code of docs/tutorial-file-pages.md, and that it works."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
APP = REPO / "example" / "pages"
TUTORIAL = REPO / "docs" / "tutorial-file-pages.md"
FILES = ["doctemplate_types.py", "storage.py", "forms.py", "views.py", "urls.py",
         "templates/pages/page_edit.html", "templates/pages/page_view.html"]

BODY = (
    "<h1>About {{ 7*7 }}</h1><script>alert(1)</script>"
    '<p onclick="x()">Today: <span data-tp="dynamic" data-key="today">Today</span></p>'
)


def test_tutorial_shows_the_demo_code():
    """Every file of the app appears in the tutorial, character for character."""
    tutorial = TUTORIAL.read_text(encoding="utf-8").replace("\r\n", "\n")
    blocks = {name: code for name, code in re.findall(
        r"^`pages/([\w./]+)`:\n\n```\w+\n(.*?)\n```$", tutorial, flags=re.M | re.S)}
    assert sorted(blocks) == sorted(FILES)
    for name in FILES:
        source = (APP / name).read_text(encoding="utf-8").replace("\r\n", "\n").rstrip("\n")
        assert blocks[name] == source, f"docs/tutorial-file-pages.md and example/pages/{name} differ"


@pytest.fixture
def pages(settings, tmp_path, monkeypatch):
    from templates_pro import registry

    monkeypatch.syspath_prepend(str(REPO / "example"))
    settings.INSTALLED_APPS = [*settings.INSTALLED_APPS, "pages"]
    settings.ROOT_URLCONF = "pages.urls"
    settings.PAGES_DIR = tmp_path / "stored"  # does not exist until the first save
    import pages.doctemplate_types as types

    registry.register(types.PageType)  # a no-op on first import, needed after unregister()
    yield settings.PAGES_DIR
    registry.unregister("page")
    for name in [m for m in sys.modules if m == "pages" or m.startswith("pages.")]:
        del sys.modules[name]


def picker(html: str) -> tuple[list[str], str]:
    """The (values, selected value) of the list of stored pages on the edit page."""
    select = re.search(r'<select id="page-picker".*?</select>', html, flags=re.S).group(0)
    selected = re.findall(r'<option value="([^"]*)" selected>', select)
    return re.findall(r'<option value="([^"]*)"', select), (selected[0] if selected else "")


@pytest.mark.django_db
def test_save_then_view(client, pages):
    assert b"data-tp-editor" in client.get("/pages/edit/").content
    response = client.post("/pages/edit/", {"page_slug": "about", "body": BODY})
    assert response.status_code == 302 and response["Location"] == "/pages/view/?page_slug=about"
    assert [f.name for f in pages.iterdir()] == ["about.dtp"]
    stored = (pages / "about.dtp").read_text(encoding="utf-8")
    assert "<script" not in stored and "onclick" not in stored and 'data-key="today"' in stored
    html = client.get("/pages/view/", {"page_slug": "about"}).content.decode()
    assert '<main class="tp-document"><h1>About &#123;&#123; 7*7 &#125;&#125;</h1>' in html
    assert "data-tp" not in html and "<script" not in html


@pytest.mark.django_db
def test_the_list_opens_a_page_and_saving_keeps_or_adds_a_file(client, pages):
    assert picker(client.get("/pages/edit/").content.decode()) == ([""], "")  # no folder yet
    client.post("/pages/edit/", {"page_slug": "about", "body": "<p>First</p>"})
    client.post("/pages/edit/", {"page_slug": "Zebra", "body": "<p>Stripes</p>"})
    (pages / "not a slug.dtp").write_text("<p>x</p>", encoding="utf-8")
    (pages / "notes.txt").write_text("x", encoding="utf-8")

    # a new page: every stored page is offered, none is selected
    assert picker(client.get("/pages/edit/").content.decode()) == (["", "about", "Zebra"], "")
    # choosing one sends ?page_slug=: its content and slug are in the form, and it is selected
    html = client.get("/pages/edit/", {"page_slug": "about"}).content.decode()
    assert picker(html)[1] == "about"
    assert 'name="page_slug" value="about"' in html and "&lt;p&gt;First&lt;/p&gt;" in html

    # the same slug replaces the file; a new slug adds one and leaves the opened page alone
    client.post("/pages/edit/", {"page_slug": "about", "body": "<p>Second</p>"})
    assert (pages / "about.dtp").read_text(encoding="utf-8") == "<p>Second</p>"
    client.post("/pages/edit/", {"page_slug": "contact", "body": "<p>Second, copied</p>"})
    assert (pages / "about.dtp").read_text(encoding="utf-8") == "<p>Second</p>"
    assert (pages / "contact.dtp").read_text(encoding="utf-8") == "<p>Second, copied</p>"
    assert picker(client.get("/pages/edit/").content.decode())[0] == ["", "about", "contact", "Zebra"]

    # a slug without a file starts an empty page with that slug
    html = client.get("/pages/edit/", {"page_slug": "fresh"}).content.decode()
    assert picker(html)[1] == "" and 'name="page_slug" value="fresh"' in html
    assert 'name="page_slug" value' not in client.get(
        "/pages/edit/", {"page_slug": "../about"}).content.decode()


@pytest.mark.django_db
def test_bad_slugs_and_variables_are_refused(client, pages):
    for slug in ("../about", "a.b", "missing", ""):
        assert client.get("/pages/view/", {"page_slug": slug}).status_code == 404
    response = client.post("/pages/edit/", {"page_slug": "../x", "body": BODY})
    assert response.status_code == 200 and b"errorlist" in response.content
    variable = '<p><span data-tp="var" data-path="invoice.number">N</span></p>'
    response = client.post("/pages/edit/", {"page_slug": "v", "body": variable})
    assert response.status_code == 200 and b"unknown variable" in response.content
    assert not pages.exists()


@pytest.mark.django_db
def test_a_hand_edited_file_is_cleaned_on_view(client, pages):
    pages.mkdir()
    (pages / "raw.dtp").write_text("<p>Hi</p><script>alert(1)</script>", encoding="utf-8")
    html = client.get("/pages/view/", {"page_slug": "raw"}).content.decode()
    assert "<p>Hi</p>" in html and "alert(1)" not in html


@pytest.mark.django_db
def test_tutorial_link_is_optional(client, pages, settings):
    client.post("/pages/edit/", {"page_slug": "about", "body": "<p>Hi</p>"})
    urls = ["/pages/edit/", "/pages/view/?page_slug=about"]
    assert all(b"Tutorial" not in client.get(url).content for url in urls)
    settings.PAGES_TUTORIAL_URL = "/docs/tutorial-file-pages/"
    for url in urls:
        assert b'<a href="/docs/tutorial-file-pages/">Tutorial' in client.get(url).content
