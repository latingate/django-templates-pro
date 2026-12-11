from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_slug

EXTENSION = ".dtp"


def pages_dir() -> Path:
    folder = getattr(settings, "PAGES_DIR", None)
    return Path(folder) if folder else Path(settings.BASE_DIR) / "pages_data"


def is_slug(text: str) -> bool:
    """True for letters, digits, "-" and "_" only: no dots, slashes or drive letters."""
    try:
        validate_slug(text)
    except ValidationError:
        return False
    return True


def page_path(slug: str) -> Path:
    """Path of the file for ``slug``. Raises ValueError for anything but a slug."""
    if not is_slug(slug):
        raise ValueError(f"not a page slug: {slug!r}")
    return pages_dir() / f"{slug}{EXTENSION}"


def list_pages() -> list[str]:
    """The slugs of the stored pages, in alphabetical order."""
    files = pages_dir().glob(f"*{EXTENSION}")
    return sorted((f.stem for f in files if is_slug(f.stem)), key=str.lower)


def load_page(slug: str) -> str | None:
    """The stored HTML of a page, or None when there is no such page."""
    if not is_slug(slug):
        return None
    path = page_path(slug)
    return path.read_text(encoding="utf-8") if path.is_file() else None


def save_page(slug: str, html: str) -> Path:
    """Write the page: over the existing file for a known slug, as a new file otherwise."""
    path = page_path(slug)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(html, encoding="utf-8")
    temp.replace(path)  # a reader never sees a half-written file
    return path
