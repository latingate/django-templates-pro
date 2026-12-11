from pathlib import Path

from django.conf import settings
from django.core.validators import validate_slug

EXTENSION = ".pag"


def pages_dir() -> Path:
    folder = getattr(settings, "PAGES_DIR", None)
    return Path(folder) if folder else Path(settings.BASE_DIR) / "pages_data"


def page_path(slug: str) -> Path:
    """Path of the file for ``slug``. Raises ValidationError for anything but a slug."""
    validate_slug(slug)  # letters, digits, "-" and "_" only: no dots, slashes or drive letters
    return pages_dir() / f"{slug}{EXTENSION}"


def load_page(slug: str) -> str | None:
    path = page_path(slug)
    return path.read_text(encoding="utf-8") if path.is_file() else None


def save_page(slug: str, html: str) -> Path:
    path = page_path(slug)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(html, encoding="utf-8")
    temp.replace(path)  # a reader never sees a half-written file
    return path
