"""Image uploads from the editor.

The editor posts a file to ``templates_pro:upload_image``; the file is checked
and saved to the default storage under ``IMAGE_UPLOAD_TO``, and the editor
inserts the returned URL. The default storage is used because the PDF/DOCX URL
fetcher reads ``MEDIA_URL`` files through it.

Who may upload is ``TEMPLATES_PRO["UPLOAD_PERMISSION"]``:

* a permission string (default ``"templates_pro.change_documenttemplate"``),
* ``None``: any logged-in user,
* a callable ``(request) -> bool``: your own rule (only called for logged-in users),
* ``False``: uploads are off (no endpoint, no upload controls in the editor).
"""

from __future__ import annotations

import uuid

from django.core.files.storage import default_storage
from django.utils import timezone

from .conf import tp_settings

#: Formats every output can embed (python-docx has no WebP; SVG can carry scripts).
IMAGE_TYPES = {"png": "image/png", "jpg": "image/jpeg", "gif": "image/gif"}


class UploadError(ValueError):
    """A refused upload; ``status`` is the HTTP status to answer with."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def uploads_enabled() -> bool:
    return tp_settings.UPLOAD_PERMISSION is not False


def can_upload(request) -> bool:
    """Whether the request's user may upload images (see the module docstring)."""
    return check_permission(tp_settings.UPLOAD_PERMISSION, request)


def check_permission(rule, request) -> bool:
    """Apply a permission setting (``UPLOAD_PERMISSION``, ``SOURCE_PERMISSION``) to a request."""
    user = getattr(request, "user", None)
    if rule is False or user is None or not user.is_authenticated:
        return False
    if rule is None:
        return True
    if callable(rule):
        return bool(rule(request))
    return user.has_perm(rule)


def image_type(head: bytes) -> str | None:
    """The file extension for the first bytes of an allowed image, or ``None``."""
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head[:3] == b"\xff\xd8\xff":
        return "jpg"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    return None


def save_image(upload) -> str:
    """Check an uploaded file and save it; return its URL. Raises :class:`UploadError`."""
    if upload is None:
        raise UploadError("No file was sent.")
    if upload.size > tp_settings.IMAGE_MAX_SIZE:
        limit = tp_settings.IMAGE_MAX_SIZE / (1024 * 1024)
        raise UploadError(f"The image is larger than {limit:g} MB.", status=413)
    upload.seek(0)
    ext = image_type(upload.read(16))
    if ext is None:
        raise UploadError("Only PNG, JPEG and GIF images can be uploaded.", status=415)
    upload.seek(0)
    # The client's file name is never used: it could hold a path or another extension.
    name = timezone.now().strftime(tp_settings.IMAGE_UPLOAD_TO) + f"{uuid.uuid4().hex}.{ext}"
    saved = default_storage.save(name, upload)
    return default_storage.url(saved)
