"""The demo's ``pages`` app: the code of docs/recipe-file-pages.md, and that it works."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
APP = REPO / "example" / "pages"
RECIPE = REPO / "docs" / "recipe-file-pages.md"
FILES = ["doctemplate_types.py", "storage.py", "forms.py", "views.py", "urls.py",
         "templates/pages/page_edit.html", "templates/pages/page_view.html"]

BODY = (
    "<h1>About {{ 7*7 }}</h1><script>alert(1)</script>"
    '<p onclick="x()">Today: <span data-tp="dynamic" data-key="today">Today</span></p>'
)


def test_recipe_shows_the_demo_code():
    """Every file of the app appears in the recipe, character for character."""
    recipe = RECIPE.read_text(encoding="utf-8").replace("\r\n", "\n")
    blocks = {name: code for name, code in re.findall(
        r"^`pages/([\w./]+)`:\n\n```\w+\n(.*?)\n```$", recipe, flags=re.M | re.S)}
    assert sorted(blocks) == sorted(FILES)
    for name in FILES:
        source = (APP / name).read_text(encoding="utf-8").replace("\r\n", "\n").rstrip("\n")
        assert blocks[name] == source, f"docs/recipe-file-pages.md and example/pages/{name} differ"


@pytest.fixture
def pages(settings, tmp_path, monkeypatch):
    from templates_pro import registry

    monkeypatch.syspath_prepend(str(REPO / "example"))
    settings.INSTALLED_APPS = [*settings.INSTALLED_APPS, "pages"]
    settings.ROOT_URLCONF = "pages.urls"
    settings.PAGES_DIR = tmp_path
    import pages.doctemplate_types as types

    registry.register(types.PageType)  # a no-op on first import, needed after unregister()
    yield tmp_path
    registry.unregister("page")
    for name in [m for m in sys.modules if m == "pages" or m.startswith("pages.")]:
        del sys.modules[name]


@pytest.mark.django_db
def test_save_then_view(client, pages):
    assert b"data-tp-editor" in client.get("/pages/edit/").content
    response = client.post("/pages/edit/", {"page_slug": "about", "body": BODY})
    assert response.status_code == 302 and response["Location"] == "/pages/view/?page_slug=about"
    stored = (pages / "about.pag").read_text(encoding="utf-8")
    assert "<script" not in stored and "onclick" not in stored and 'data-key="today"' in stored
    html = client.get("/pages/view/", {"page_slug": "about"}).content.decode()
    assert '<main class="tp-document"><h1>About &#123;&#123; 7*7 &#125;&#125;</h1>' in html
    assert "data-tp" not in html and "<script" not in html
    # the edit page reopens a stored page
    assert b"About" in client.get("/pages/edit/", {"page_slug": "about"}).content


@pytest.mark.django_db
def test_bad_slugs_and_variables_are_refused(client, pages):
    for slug in ("../about", "a.b", "missing", ""):
        assert client.get("/pages/view/", {"page_slug": slug}).status_code == 404
    response = client.post("/pages/edit/", {"page_slug": "../x", "body": BODY})
    assert response.status_code == 200 and b"errorlist" in response.content
    variable = '<p><span data-tp="var" data-path="invoice.number">N</span></p>'
    response = client.post("/pages/edit/", {"page_slug": "v", "body": variable})
    assert response.status_code == 200 and b"unknown variable" in response.content
    assert not list(pages.iterdir())


@pytest.mark.django_db
def test_a_hand_edited_file_is_cleaned_on_view(client, pages):
    (pages / "raw.pag").write_text("<p>Hi</p><script>alert(1)</script>", encoding="utf-8")
    html = client.get("/pages/view/", {"page_slug": "raw"}).content.decode()
    assert "<p>Hi</p>" in html and "alert(1)" not in html
