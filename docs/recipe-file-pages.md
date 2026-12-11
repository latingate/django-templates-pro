# Recipe: pages stored in files

This recipe builds a small "pages" feature in your own Django project, with
the package's editor and no database table of its own:

- **`/pages/edit/`**: a form with a `page_slug` input and the WYSIWYG editor.
  Submitting it saves the editor's content to a file named `<page_slug>.pag`.
- **`/pages/view/?page_slug=about`**: reads `about.pag` and shows it as a web page.

Both pages are complete HTML documents; their full source is in
[step 5](#step-5-page-1-the-form) and [step 6](#step-6-page-2-the-display-page).
The demo project runs this exact code as its `pages` app (`example/pages/`):
open `/pages/edit/` there to try it first.

## Before you start

- `django-templates-pro` is installed and `"templates_pro"` is in
  `INSTALLED_APPS` ([installation.md](installation.md)).
- `django.contrib.staticfiles` is enabled, so the editor's JavaScript and CSS
  are served.

The two pages are **Django templates**, not plain `.html` files in a static
folder. A plain file cannot work here: the form needs a CSRF token, the
editor needs its configuration from the server, and something on the server
has to write the `.pag` file. Each template is still a whole HTML document,
from `<!DOCTYPE html>` to `</html>`, with no base template.

## Files you will create

The recipe uses an app named `pages`. Create it with
`python manage.py startapp pages`, add `"pages"` to `INSTALLED_APPS`, and add
these files:

```text
pages/
    doctemplate_types.py          step 1
    storage.py                    step 2
    forms.py                      step 3
    views.py                      step 4
    urls.py                       step 4
    templates/pages/page_edit.html    step 5
    templates/pages/page_view.html    step 6
```

## Step 1: a template type without variables

The editor offers the variables of a template type. A free-text page has
none, so register a type with an empty schema. The package finds
`doctemplate_types.py` in every installed app by itself.

`pages/doctemplate_types.py`:

```python
from templates_pro import TemplateType, register


@register
class PageType(TemplateType):
    """Free-text pages: no variables, so the editor's picker offers no fields."""

    key = "page"
    label = "Page"
    schema = {}
```

The type also appears in the admin's *Template type* list. That is harmless;
templates of this type simply have no fields.

## Step 2: reading and writing the `.pag` files

`pages/storage.py`:

```python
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
```

Choose the folder in `settings.py`. Without the setting, the files go to
`<BASE_DIR>/pages_data/`.

```python
PAGES_DIR = BASE_DIR / "pages_data"
```

Keep the folder outside `STATIC_ROOT` and `MEDIA_ROOT`, so the raw files are
only reachable through the display view.

`validate_slug` is what makes the file name safe. A slug holds only letters,
digits, `-` and `_`, so `../settings` or `a.b` is refused before a path is
built.

## Step 3: the form

`pages/forms.py`:

```python
from django import forms
from django.core.exceptions import ValidationError

from templates_pro.core.compiler import compile_html, sanitize_html
from templates_pro.models import TemplateBlock
from templates_pro.registry import get_type
from templates_pro.services import get_constants
from templates_pro.widgets import TemplateEditorWidget

PAGE_TOOLBAR = [
    "undo", "redo", "|", "blockType", "fontSize", "|",
    "bold", "italic", "underline", "strike", "color", "highlight", "clear", "|",
    "alignLeft", "alignCenter", "alignRight", "alignJustify", "textDirection", "|",
    "bulletList", "orderedList", "blockquote", "hr", "|", "link", "image", "table", "|",
    "constant", "dynamic", "block", ">", "fullscreen",
]


class PageForm(forms.Form):
    page_slug = forms.SlugField(max_length=80, label="Page slug")
    body = forms.CharField(label="Content", widget=TemplateEditorWidget(
        template_type="page", toolbar=PAGE_TOOLBAR, preview=False, height=480,
        placeholder="Write the page…"))

    def clean_body(self):
        body = sanitize_html(self.cleaned_data["body"])
        result = compile_html(
            body, schema=get_type("page").schema, constants=set(get_constants()),
            blocks=set(TemplateBlock.objects.values_list("slug", flat=True)))
        if result.errors:
            raise ValidationError(result.errors)
        return body
```

- `page_slug` is a `SlugField`, so the form refuses a bad slug with a normal
  field error.
- `template_type="page"` ties the editor to the type from step 1.
- `PAGE_TOOLBAR` is the `full` preset without the *Field*, *Repeat* and
  *Condition* buttons, which need variables, and without *Preview*. Constants,
  dates and blocks stay available. All item names are listed in
  [editor.md](editor.md#toolbar-items).
- `clean_body` cleans the HTML with `sanitize_html` and then compiles it. An
  unknown constant, a missing block or a variable gives a form error, and
  nothing is saved.

## Step 4: the views and URLs

`pages/views.py`:

```python
from types import SimpleNamespace

from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse

from templates_pro.conf import tp_settings
from templates_pro.core.compiler import compile_html
from templates_pro.core.engine import TemplateRenderError
from templates_pro.core.formatting import direction_for
from templates_pro.core.renderers import BASE_CSS
from templates_pro.services import render_body
from templates_pro.themes import theme_css

from .forms import PageForm
from .storage import load_page, save_page


def page_edit(request):
    """The form: page_slug + editor. Saving writes <PAGES_DIR>/<page_slug>.pag."""
    if request.method == "POST":
        form = PageForm(request.POST)
        if form.is_valid():
            slug = form.cleaned_data["page_slug"]
            save_page(slug, form.cleaned_data["body"])
            return redirect(f"{reverse('page_view')}?page_slug={slug}")
    else:
        # /pages/edit/?page_slug=about opens an existing page for editing.
        slug = request.GET.get("page_slug", "")
        try:
            body = load_page(slug) if slug else None
        except ValidationError:
            slug, body = "", None
        form = PageForm(initial={"page_slug": slug, "body": body or ""})
    return render(request, "pages/page_edit.html", {"form": form})


def page_view(request):
    """/pages/view/?page_slug=about shows the page stored in about.pag."""
    slug = request.GET.get("page_slug", "")
    try:
        body = load_page(slug)
    except ValidationError:
        body = None
    if body is None:
        raise Http404("No such page")
    # The file is compiled again on every view, so a hand-edited file is cleaned too.
    result = compile_html(body, schema={})
    if result.errors:
        raise Http404("This page cannot be shown")
    locale = tp_settings.locale
    page = SimpleNamespace(compiled=result.source, header_block=None, footer_block=None)
    try:
        content, _header, _footer = render_body(page, {}, locale=locale, request=request)
    except TemplateRenderError:
        raise Http404("This page cannot be shown") from None
    return render(request, "pages/page_view.html", {
        "page_slug": slug,
        "content": content,
        "css": BASE_CSS + theme_css(tp_settings.DEFAULT_THEME),
        "lang": locale.split("_")[0].lower(),
        "direction": direction_for(locale),
    })
```

`pages/urls.py`:

```python
from django.urls import path

from . import views

urlpatterns = [
    path("pages/edit/", views.page_edit, name="page_edit"),
    path("pages/view/", views.page_view, name="page_view"),
]
```

Include them in the project's `urls.py`:

```python
urlpatterns = [
    # ...
    path("", include("pages.urls")),
]
```

How the display view works:

1. It reads the file. A missing page or a `page_slug` that is not a slug
   gives a 404.
2. `compile_html` turns the stored HTML into a template. This runs on every
   request, so a `.pag` file that someone edited by hand goes through the
   sanitiser too. `schema={}` means "no variables allowed".
3. `render_body` fills in the chips: a *Today* chip becomes the date, a
   constant becomes its value, a block becomes the block's content. It
   returns the content as an HTML fragment.
4. The fragment goes into your own page (step 6), together with the
   package's base CSS and the CSS of the default theme.

`render_body` takes a template object and reads three attributes from it:
`compiled`, `header_block` and `footer_block`. The `SimpleNamespace` supplies
them ([rendering.md](rendering.md#the-services-api)).

## Step 5: page 1, the form

`pages/templates/pages/page_edit.html`:

```django
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Edit a page</title>
{{ form.media }}
<style>
  body { font: 15px/1.55 system-ui, -apple-system, "Segoe UI", sans-serif; margin: 0;
         color: #1f2937; background: #f8fafc; }
  main { max-width: 960px; margin: 0 auto; padding: 28px 16px; }
  h1 { font-size: 24px; margin: 0 0 20px; }
  label { display: block; font-weight: 600; margin: 18px 0 6px; }
  input[type=text] { font: inherit; padding: 7px 10px; width: 320px; max-width: 100%;
                     border: 1px solid #cbd5e1; border-radius: 6px; }
  .help { color: #64748b; font-size: 13px; margin: 4px 0 0; }
  .errorlist { color: #b91c1c; margin: 6px 0; padding-left: 18px; }
  button { margin-top: 20px; background: #0f766e; color: #fff; border: 0; border-radius: 8px;
           padding: 10px 18px; font: inherit; cursor: pointer; }
</style>
</head>
<body>
<main>
  <h1>Edit a page</h1>
  <form method="post" action="{% url 'page_edit' %}">
    {% csrf_token %}
    {{ form.non_field_errors }}

    <label for="{{ form.page_slug.id_for_label }}">Page slug</label>
    {{ form.page_slug }}
    <p class="help">Letters, digits, "-" and "_". The page is saved as <code>&lt;slug&gt;.pag</code>.</p>
    {{ form.page_slug.errors }}

    <label for="{{ form.body.id_for_label }}">Content</label>
    {{ form.body }}
    {{ form.body.errors }}

    <button type="submit">Save page</button>
  </form>
</main>
</body>
</html>
```

What matters in this file:

- `{{ form.media }}` in `<head>` loads the editor's script and stylesheet.
  Without it you see an empty box.
- `{{ form.body }}` prints the editor: a hidden `<textarea name="body">` that
  always holds the current HTML, plus the editor's configuration as JSON. A
  normal form submit therefore sends the content, with no JavaScript of yours.
- `{% csrf_token %}` is required for the POST.
- Opening `/pages/edit/?page_slug=about` loads `about.pag` into the editor,
  so the same page edits existing pages. Saving with an existing slug
  replaces that file.

## Step 6: page 2, the display page

`pages/templates/pages/page_view.html`:

```django
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ direction }}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ page_slug }}</title>
<style>{{ css|safe }}</style>
<style>
  body { margin: 0; background: #f8fafc; }
  .page { max-width: 800px; margin: 32px auto; padding: 32px 40px; background: #fff;
          border: 1px solid #e2e8f0; border-radius: 10px; }
  .page-tools { max-width: 800px; margin: 0 auto 32px; padding: 0 4px;
                font: 13px system-ui, sans-serif; }
</style>
</head>
<body>
<div class="page">
  <main class="tp-document">{{ content|safe }}</main>
</div>
<p class="page-tools"><a href="{% url 'page_edit' %}?page_slug={{ page_slug|urlencode }}">Edit this page</a></p>
</body>
</html>
```

What matters in this file:

- `class="tp-document"` on the element around the content. The base CSS and
  the theme CSS target this class (tables, images, direction of each
  paragraph).
- `{{ content|safe }}` is safe to print unescaped because the content left
  the package's sanitiser and sandbox in the view. Never print the raw file
  this way.
- `{{ css|safe }}` holds CSS from the package and from your theme settings,
  not from page authors.
- Everything else is yours: add your header, navigation and styles around
  the `<main>` element.

## Try it

1. Run the server and open `/pages/edit/`.
2. Type `about` as the slug, write something, insert a date with
   **Date & time**, and press **Save page**.
3. You land on `/pages/view/?page_slug=about`. The file
   `pages_data/about.pag` now exists and holds the stored HTML:

   ```html
   <h1>About us</h1><p>Updated on <span data-tp="dynamic" data-key="today">Today</span></p>
   ```

   The display page shows the same content with the chip replaced:
   `Updated on 11 Dec 2026`.
4. `/pages/view/?page_slug=missing` and `/pages/view/?page_slug=../about`
   both answer 404.

## Security

- **Anyone can edit.** The edit view has no login check, so every visitor
  who can reach `/pages/edit/` can create pages and overwrite existing ones.
  That suits an intranet or a prototype. On a public site, protect the view:

  ```python
  from django.contrib.auth.decorators import login_required

  @login_required
  def page_edit(request):
      ...
  ```

  Without that, also expect files to pile up: each save may create a new
  file, and a request body may be as large as Django's
  `DATA_UPLOAD_MAX_MEMORY_SIZE` (2.5 MB by default).
- **What an editor cannot do**, logged in or not: add scripts, event
  handlers, iframes or `javascript:` links (the sanitiser drops them), run
  template code (typed `{{ 7*7 }}` is printed as text), or write outside
  `PAGES_DIR` (the slug check). See [security.md](security.md).
- Keep the three safeguards when you change the code: the slug check in
  `page_path`, the compile step in `page_view`, and `{% csrf_token %}` in the
  form.

## Variations

- **Right-to-left pages.** The display page follows the project's locale
  (`TEMPLATES_PRO["DEFAULT_LOCALE"]`). For a fixed direction, pass
  `direction="rtl"` to the widget and use `"direction": "rtl"` in the view.
- **Another theme.** Replace `tp_settings.DEFAULT_THEME` with a theme key
  such as `"modern"`, or drop `theme_css(...)` and style `.tp-document`
  yourself.
- **A list of pages.** `sorted(p.stem for p in pages_dir().glob("*.pag"))`
  gives the slugs.
- **No page of your own.** `services.preview_document(body, "page", fmt="html")`
  returns a complete HTML document built by the package (`doc, errors`);
  return `doc.as_response(attachment=False)` from the view. You then style it
  only through the theme and `extra_css`.
- **PDF of a page.** The same call with `fmt="pdf"` returns the page as a PDF.
