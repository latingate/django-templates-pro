"""HTML source mode and email-safe HTML: sanitiser rules, the widget's `source` option,
SOURCE_PERMISSION, and saving what source mode wrote."""

import json
from pathlib import Path

import pytest
from django.contrib.auth.models import Permission, User
from django.core.checks import run_checks
from django.test import RequestFactory
from django.urls import reverse

from templates_pro import services
from templates_pro.core.compiler import compile_html, sanitize_html
from templates_pro.forms import TemplateBlockForm
from templates_pro.models import DocumentTemplate, TemplateBlock
from templates_pro.widgets import (
    TemplateEditorWidget,
    bind_request,
    editor_config,
    source_allowed,
)

from .test_contract import SIGNATURE_CASES, normalized

SIGNATURES = Path(__file__).parent / "fixtures" / "signatures"


def _tp(settings, **values):
    settings.TEMPLATES_PRO = {**getattr(settings, "TEMPLATES_PRO", {}), **values}


# -- sanitiser -------------------------------------------------------------------------

def test_legacy_table_attributes_kept():
    html = ('<table width="100%" height="40" align="center" cellpadding="4" cellspacing="0" '
            'border="0" bgcolor="#F2F4F7"><tbody><tr height="20" align="left" valign="top" '
            'bgcolor="white"><td width="140" valign="middle" align="right" bgcolor="#fff">a</td>'
            '<th width="50%" height="12px">b</th></tr></tbody></table>'
            '<div align="center"><img src="/static/x.png" width="20" height="20" border="0"></div>')
    assert normalized(sanitize_html(html)) == normalized(html)
    assert normalized(compile_html(html).source) == normalized(html)


@pytest.mark.parametrize("attr", [
    'width="100px;color:red"', 'width="-1"', 'width="1e9"', 'height="calc(1px)"',
    'bgcolor="red;x"', 'bgcolor="url(x)"', 'bgcolor="#12"" onload="x"',
    'align="evil"', 'valign="expression(alert(1))"', 'border="1px"', 'cellpadding="9999"',
])
def test_bad_legacy_values_dropped(attr):
    name = attr.split("=")[0]
    out = sanitize_html(f"<table {attr}><tbody><tr><td {attr}>x</td></tr></tbody></table>")
    assert f" {name}=" not in out and "onload" not in out and "expression" not in out
    assert ">x<" in out


@pytest.mark.parametrize("html,bad", [
    # event handlers on the newly allowed tags and attributes
    ('<table onmouseover="x()"><tbody><tr><td onclick="x()">a</td></tr></tbody></table>', "on"),
    ('<div align="center" onfocus="x()">a</div>', "onfocus"),
    ('<img src="/x.png" border="0" onerror="x()">', "onerror"),
    ('<td bgcolor="#fff" onload="x()">a</td>', "onload"),
    # attribute injection through the legacy attributes
    ('<td bgcolor=\'#fff" onmouseover="x()\'>a</td>', "onmouseover"),
    ('<td width=\'100" onload="x()\'>a</td>', "onload"),
    # javascript: URLs, also hidden by entities, whitespace and case
    ('<a href="javascript:alert(1)">a</a>', "alert"),
    ('<a href="&#106;avascript:alert(1)">a</a>', "alert"),
    ('<a href="java\tscript:alert(1)">a</a>', "alert"),
    ('<a href=" JaVaScRiPt:alert(1)">a</a>', "alert"),
    ('<a href="vbscript:msgbox(1)">a</a>', "msgbox"),
    ('<a href="data:text/html,<script>alert(1)</script>">a</a>', "alert"),
    ('<img src="javascript:alert(1)">', "alert"),
    # style: expression(), url(javascript:) and other tricks
    ('<td style="width: expression(alert(1))">a</td>', "expression"),
    ('<td style="background: url(javascript:alert(1))">a</td>', "javascript"),
    ('<td style="background: url(&quot;javascript:alert(1)&quot;)">a</td>', "javascript"),
    ('<div style="background:u\\rl(javascript:alert(1))">a</div>', "javascript"),
    ('<div style="behavior: url(x.htc)">a</div>', "behavior"),
    ('<div style="-moz-binding: url(x.xml#xss)">a</div>', "binding"),
    ('<span style="color: red; /* */ background: url(x)">a</span>', "url("),
    ('<p style="font-family: x</p><script>alert(1)</script>">a</p>', "script"),
    # dropped elements
    ("<script>alert(1)</script>", "script"),
    ("<iframe src='https://x'></iframe>", "iframe"),
    ("<object data='x.swf'></object>", "object"),
    ("<embed src='x.swf'>", "embed"),
    ("<form action='https://x'><input name='p'></form>", "form"),
    ("<style>body{background:url(javascript:x)}</style>", "javascript"),
])
def test_email_html_stays_safe(html, bad):
    assert bad not in sanitize_html(html).lower()
    assert bad not in compile_html(html).source.lower()


def test_email_style_properties_kept():
    html = ('<td style="display: block; mso-line-height-rule: exactly; background: #fff; '
            'border-spacing: 0; table-layout: fixed; max-height: 40px">a</td>')
    out = sanitize_html(f"<table><tbody><tr>{html}</tr></tbody></table>")
    for prop in ("display: block", "mso-line-height-rule: exactly", "background: #fff",
                 "border-spacing: 0", "table-layout: fixed", "max-height: 40px"):
        assert prop in out


@pytest.mark.django_db
@pytest.mark.parametrize("source", SIGNATURE_CASES, ids=lambda p: p.stem)
def test_signature_renders_in_every_format(source):
    """Email HTML renders as written in HTML, and PDF/DOCX/TXT still work with it."""
    t = DocumentTemplate(name="Sig", slug="sig", template_type="letter",
                         body=source.read_text(encoding="utf-8"),
                         output_formats=["html", "pdf", "docx", "txt"])
    t.full_clean()
    t.save()
    html = services.render(t, sample=True, fmt="html").text
    assert 'cellpadding="0"' in html
    assert services.render(t, sample=True, fmt="pdf").content.startswith(b"%PDF")
    assert services.render(t, sample=True, fmt="docx").content[:2] == b"PK"
    assert services.render(t, sample=True, fmt="txt").text.strip()


# -- widget, settings, permission -------------------------------------------------------

def _request(user):
    request = RequestFactory().get("/")
    request.user = user
    return request


@pytest.mark.django_db
def test_source_follows_preset_option_and_setting(settings):
    assert source_allowed(preset="full") is True
    assert source_allowed(preset="simple") is False
    assert source_allowed(preset="minimal", source=True) is True
    assert source_allowed(preset="full", source=False) is False
    _tp(settings, EDITOR={"source": True})
    assert source_allowed(preset="simple") is True
    _tp(settings, EDITOR={"source": False})
    assert source_allowed(preset="full") is False
    assert source_allowed(preset="full", source=True) is True
    _tp(settings, EDITOR={}, SOURCE_PERMISSION=False)
    assert source_allowed(preset="full", source=True) is False


@pytest.mark.django_db
def test_source_permission_per_user(settings):
    admin = User.objects.create_superuser("a", "a@example.com", "pw")
    staff = User.objects.create_user("s", password="pw", is_staff=True)
    assert source_allowed(preset="full", request=_request(admin)) is True
    assert source_allowed(preset="full", request=_request(staff)) is False
    staff.user_permissions.add(Permission.objects.get(codename="change_documenttemplate"))
    staff = User.objects.get(pk=staff.pk)  # fresh permission cache
    assert source_allowed(preset="full", request=_request(staff)) is True
    _tp(settings, SOURCE_PERMISSION=lambda request: request.user.username == "nobody")
    assert source_allowed(preset="full", request=_request(admin)) is False
    _tp(settings, SOURCE_PERMISSION=None)
    other = User.objects.create_user("o", password="pw")
    assert source_allowed(preset="full", request=_request(other)) is True
    from django.contrib.auth.models import AnonymousUser
    assert source_allowed(preset="full", request=_request(AnonymousUser())) is False


@pytest.mark.django_db
def test_editor_config_carries_source():
    config = editor_config(preset="full")
    assert config["source"] is True
    assert config["sourceViewUrl"].endswith("templates_pro/editor/templates-pro-source.js")
    assert editor_config(preset="simple")["source"] is False


@pytest.mark.django_db
def test_bind_request_reaches_the_widget():
    staff = User.objects.create_user("s", password="pw", is_staff=True)
    form = TemplateBlockForm()
    bind_request(form, _request(staff))
    assert isinstance(form.fields["body"].widget, TemplateEditorWidget)
    html = str(form["body"])
    config = json.loads(html.split('type="application/json">', 1)[1].split("</script>", 1)[0])
    assert config["source"] is False
    # The class-level widget is not touched: another form instance has no request.
    assert TemplateBlockForm().fields["body"].widget.request is None


def _admin_config(client, url):
    html = client.get(url).content.decode()
    raw = html.split('id="id_body_tpconfig" type="application/json">', 1)[1].split("</script>")[0]
    return json.loads(raw)


@pytest.mark.django_db
def test_admin_gives_the_widget_the_request(client, settings):
    admin = User.objects.create_superuser("a", "a@example.com", "pw")
    client.force_login(admin)
    url = reverse("admin:templates_pro_templateblock_add")
    assert _admin_config(client, url)["source"] is True
    _tp(settings, SOURCE_PERMISSION=lambda request: False)
    assert _admin_config(client, url)["source"] is False
    _tp(settings, SOURCE_PERMISSION=False)
    assert _admin_config(client, url)["source"] is False


@pytest.mark.django_db
@pytest.mark.parametrize("source", SIGNATURE_CASES, ids=lambda p: p.stem)
def test_saving_source_html_keeps_it(client, source):
    """What source mode puts in the form field is what gets stored."""
    client.force_login(User.objects.create_superuser("a", "a@example.com", "pw"))
    html = source.read_text(encoding="utf-8")
    r = client.post(reverse("admin:templates_pro_templateblock_add"), {
        "name": "Signature", "slug": "signature", "category": "content", "description": "",
        "body": html, "is_active": "on",
    })
    assert r.status_code == 302, r.content.decode()[:2000]
    assert normalized(TemplateBlock.objects.get(slug="signature").body) == normalized(html)


@pytest.mark.parametrize("value,ok", [
    ("templates_pro.change_documenttemplate", True), (None, True), (False, True),
    (lambda request: True, True), ("change_documenttemplate", False), (1, False),
])
def test_source_permission_check(settings, value, ok):
    _tp(settings, SOURCE_PERMISSION=value)
    ids = {m.id for m in run_checks()}
    assert ("templates_pro.E008" not in ids) is ok
