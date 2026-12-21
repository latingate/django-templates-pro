from __future__ import annotations

import json

import pytest
from django.contrib.auth.models import User
from django.core.checks import run_checks
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from templates_pro.widgets import editor_config

pytestmark = pytest.mark.django_db

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
GIF = b"GIF89a" + b"\x00" * 64
SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)
    return tmp_path


def _tp(settings, **values):
    settings.TEMPLATES_PRO = {**settings.TEMPLATES_PRO, **values}


def _post(client, content, name="photo.png", content_type="image/png"):
    return client.post(reverse("templates_pro:upload_image"),
                       {"file": SimpleUploadedFile(name, content, content_type=content_type)})


@pytest.fixture
def admin_client(client):
    client.force_login(User.objects.create_superuser("admin", "a@example.com", "pw"))
    return client


@pytest.fixture
def user_client(client):
    client.force_login(User.objects.create_user("u", password="pw"))
    return client


@pytest.mark.parametrize("content,ext", [(PNG, "png"), (JPEG, "jpg"), (GIF, "gif")])
def test_upload_saves_image(admin_client, media, content, ext):
    r = _post(admin_client, content, name="../../evil.php")
    assert r.status_code == 200
    url = r.json()["url"]
    assert url.startswith("/media/templates_pro/images/") and url.endswith(f".{ext}")
    assert "evil" not in url  # the client's file name is never used
    name = url[len("/media/"):]
    with default_storage.open(name, "rb") as fh:
        assert fh.read() == content


def test_uploaded_image_is_fetchable_for_pdf(admin_client):
    from templates_pro.fetchers import safe_url_fetcher

    url = _post(admin_client, PNG).json()["url"]
    assert safe_url_fetcher(url)["string"] == PNG


@pytest.mark.parametrize("content,name", [
    (SVG, "x.svg"),
    (b"RIFF\x00\x00\x00\x00WEBPVP8 ", "x.webp"),
    (b"<html><script>alert(1)</script>", "x.png"),  # the extension does not count
    (b"", "x.png"),
])
def test_upload_refuses_other_files(admin_client, media, content, name):
    r = _post(admin_client, content, name=name)
    assert r.status_code == 415 and "error" in r.json()
    assert not any(p.is_file() for p in media.rglob("*"))


def test_upload_size_limit(admin_client, settings):
    _tp(settings, IMAGE_MAX_SIZE=32)
    r = _post(admin_client, PNG)
    assert r.status_code == 413


def test_upload_without_file(admin_client):
    r = admin_client.post(reverse("templates_pro:upload_image"), {})
    assert r.status_code == 400


def test_upload_needs_post(admin_client):
    assert admin_client.get(reverse("templates_pro:upload_image")).status_code == 405


def test_upload_anonymous_is_refused(client, settings):
    _tp(settings, UPLOAD_PERMISSION=None)
    r = _post(client, PNG)
    assert r.status_code == 403 and "error" in r.json()


def test_upload_default_permission(user_client):
    assert _post(user_client, PNG).status_code == 403


def test_upload_permission_none_allows_logged_in(user_client, settings):
    _tp(settings, UPLOAD_PERMISSION=None)
    assert _post(user_client, PNG).status_code == 200


def test_upload_permission_string(user_client, settings):
    _tp(settings, UPLOAD_PERMISSION="templates_pro.add_templateblock")
    assert _post(user_client, PNG).status_code == 403
    from django.contrib.auth.models import Permission

    user = User.objects.get(username="u")
    user.user_permissions.add(Permission.objects.get(codename="add_templateblock"))
    assert _post(user_client, PNG).status_code == 200


def test_upload_permission_callable(user_client, settings):
    seen = []

    def rule(request):
        seen.append(request.user.username)
        return request.user.username == "u"

    _tp(settings, UPLOAD_PERMISSION=rule)
    assert _post(user_client, PNG).status_code == 200
    assert seen == ["u"]
    _tp(settings, UPLOAD_PERMISSION=lambda request: False)
    assert _post(user_client, PNG).status_code == 403


def test_upload_off(admin_client, settings):
    _tp(settings, UPLOAD_PERMISSION=False)
    assert _post(admin_client, PNG).status_code == 404
    assert editor_config()["uploadUrl"] is None


def test_upload_needs_csrf(settings):
    from django.test import Client

    client = Client(enforce_csrf_checks=True)
    client.force_login(User.objects.create_superuser("admin", "a@example.com", "pw"))
    assert _post(client, PNG).status_code == 403


def test_editor_config_upload():
    config = editor_config()
    assert config["uploadUrl"] == reverse("templates_pro:upload_image")
    assert config["imageTypes"] == ["image/gif", "image/jpeg", "image/png"]
    assert editor_config(upload=False)["uploadUrl"] is None
    json.dumps(config)


@pytest.mark.parametrize("values,check_id", [
    ({"UPLOAD_PERMISSION": "change_documenttemplate"}, "templates_pro.E006"),
    ({"UPLOAD_PERMISSION": 1}, "templates_pro.E006"),
    ({"IMAGE_MAX_SIZE": 0}, "templates_pro.E007"),
    ({"IMAGE_MAX_SIZE": "5MB"}, "templates_pro.E007"),
])
def test_upload_checks(settings, values, check_id):
    _tp(settings, **values)
    assert check_id in {m.id for m in run_checks()}


def test_upload_checks_accept_valid_values(settings):
    for rule in (None, False, "templates_pro.change_documenttemplate", lambda request: True):
        _tp(settings, UPLOAD_PERMISSION=rule)
        ids = {m.id for m in run_checks()}
        assert "templates_pro.E006" not in ids and "templates_pro.E007" not in ids
