# Installation

## Requirements

- Python 3.10+
- Django 4.2+ (tested on 4.2 LTS, 5.1, 5.2, 6.0 and 6.1). On Python 3.14, use Django 5.2.8
  or newer: older Django versions do not run on Python 3.14.
- `django.contrib.contenttypes` (used by the GeneratedDocument model) and
  `django.contrib.staticfiles` (serves the editor bundle and themes)

## Install the package

```bash
pip install django-templates-pro
```

That's all: HTML, **PDF**, DOCX and TXT output work right away, on Windows,
macOS and Linux. Every dependency ships as a wheel, so no system libraries are
needed:

| Package | For |
|---|---|
| Django, Jinja2, Babel, html2text | core, formatting, TXT |
| `typst` | PDF (the Typst compiler is bundled in the wheel) |
| `python-docx` | DOCX |

Fonts with Latin and Hebrew characters (Noto Sans, Noto Sans Hebrew) are
bundled in the package. Typst also bundles Libertinus Serif. So Hebrew and
other right-to-left documents render correctly even on a bare server.

From a private Git repository:

```bash
pip install "django-templates-pro @ git+ssh://git@github.com/<you>/django-templates-pro.git@v0.2.0"
```

The extras `[pdf]`, `[docx]` and `[all]` from 0.1 still work, but they no
longer add anything: PDF and DOCX are always included.

### Optional: WeasyPrint as the PDF engine

The default PDF engine is Typst. If you need full CSS layout in PDFs, you can
switch to WeasyPrint instead. That engine needs the Pango system library:

```bash
pip install "django-templates-pro[weasyprint]"
```

| OS | System library |
|---|---|
| Debian / Ubuntu | `apt install libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0` |
| macOS | `brew install pango` |
| Windows | MSYS2: `pacman -S mingw-w64-x86_64-pango`, then set `WEASYPRINT_DLL_DIRECTORIES=C:\msys64\mingw64\bin` |

```python
TEMPLATES_PRO = {"PDF_ENGINE": "weasyprint"}
```

If Pango is missing, `manage.py check` reports `templates_pro.W001`. See
[rendering.md](rendering.md#pdf-engines) to choose between the engines.

## Configure Django

```python
INSTALLED_APPS = [
    # ...
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "templates_pro",
]

# Optional; see settings.md for everything.
TEMPLATES_PRO = {
    "DEFAULT_CURRENCY": "EUR",
    "OUTPUT_FORMATS": ["html", "pdf", "docx", "txt"],
}
```

Add the preview URLs. The editor's **Preview** button and the admin's preview
links use them:

```python
# urls.py
from django.urls import include, path

urlpatterns = [
    # ...
    path("templates-pro/", include("templates_pro.urls")),
]
```

Then:

```bash
python manage.py migrate
python manage.py check          # reports unknown themes, misconfigured engines...
```

The admin is registered automatically: **Document templates**, **Blocks**,
**Constants** and **Generated documents**.

A new install has no content. To get ready-made templates, blocks and
constants, add `"templates_pro.samples"` to `INSTALLED_APPS` and run
`python manage.py templates_pro_samples`; see
[quickstart.md](quickstart.md#start-from-the-samples-optional).

## Upgrading

See [operations.md](operations.md#upgrading).

## Uninstalling

`pip uninstall django-templates-pro` removes only the Python files. The database
tables, their rows and the stored documents stay where they are, so a later
reinstall finds the templates, blocks and constants again. To remove everything,
clean up **before** uninstalling, while `templates_pro` is still in
`INSTALLED_APPS`:

1. Run the cleanup command. It asks for confirmation first:

   ```bash
   python manage.py templates_pro_uninstall
   ```

   It deletes the stored files of generated documents (`--keep-files` leaves
   them), drops the four tables (`templates_pro_siteconstant`,
   `templates_pro_templateblock`, `templates_pro_documenttemplate`,
   `templates_pro_generateddocument`), and removes the package's rows in
   `django_migrations`, its content types and its permissions. See
   [commands.md](commands.md#templates_pro_uninstall).

2. Remove the package from the project: `"templates_pro"` (and
   `"templates_pro.samples"`) from `INSTALLED_APPS`, the `TEMPLATES_PRO` setting,
   the `include("templates_pro.urls")` line, your `doctemplate_types.py` modules
   and every call to `templates_pro.services`. Do not run `migrate` before this
   step: it would create the tables again.

3. `pip uninstall django-templates-pro`

### If the package is already uninstalled

The migrations left with the package, so the cleanup command no longer
exists. Either reinstall the package temporarily and follow the steps above, or drop the
tables by hand, in this order (each table is referenced by the one before it):

```sql
DROP TABLE templates_pro_generateddocument;
DROP TABLE templates_pro_documenttemplate;
DROP TABLE templates_pro_templateblock;
DROP TABLE templates_pro_siteconstant;
DELETE FROM django_migrations WHERE app = 'templates_pro';
```

Do not skip the last line: if the rows stay in `django_migrations`, a later
reinstall believes the tables exist, `migrate` creates nothing and every page
fails with "no such table". Stored files are in the storage set by `STORAGE`,
under `UPLOAD_TO` (`templates_pro/generated/` in `MEDIA_ROOT` by default). Then run
`python manage.py remove_stale_contenttypes --include-stale-apps`.
