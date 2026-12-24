# Changelog

## Unreleased (0.9.0)

- **HTML source mode in the editor.** A new toolbar item, `source` (`</>`, "HTML source"),
  switches the editor to the document's HTML and back. The HTML is shown indented, with line
  numbers and colours (CodeMirror 6, in a separate file, `templates-pro-source.js`, loaded the
  first time source mode is opened; a plain text box if it cannot be loaded). Fields, blocks,
  repeats and conditions appear in their stored form, never as template syntax. Every other
  toolbar item except Preview and Full screen is disabled meanwhile, and the form field
  always holds what the source view shows. Going back warns, with the list, when the editor
  would remove part of the HTML ("Back to source" or "Remove and continue"). Source mode is
  always left to right.
- `source` is in the `full` preset. New widget options `source` (`None` = `EDITOR["source"]`)
  and `request`; new `EDITOR["source"]` (`None` = with the `full` preset only, `True` = every
  preset). New setting `SOURCE_PERMISSION` (same values as `UPLOAD_PERMISSION`, same default),
  checked when the widget knows the request: the package admin passes it; for your own admin
  classes there is `templates_pro.admin.TemplateEditorAdminMixin`, for your own views
  `templates_pro.widgets.bind_request(form, request)`. New system check `templates_pro.E008`.
  New editor config keys `source` and `sourceViewUrl`.
- **Email HTML survives the editor** (email signatures above all): inline `style` is kept as
  written on blocks, cells, tables, rows, images, links and inline formatting (before, the
  browser rewrote it: colours became `rgb()`, shorthands were expanded, unknown properties
  such as `mso-*` were dropped); tables, rows and cells keep `width`, `height`, `align`,
  `valign`, `bgcolor` (and `cellpadding`, `cellspacing`, `border` on tables); images keep
  `border`; `<div>` stays a `div`; text written straight in a cell, `div` or the document
  gets no `<p>` around it; a table written without a `<colgroup>` gets none. The sanitiser
  allows the same, with checked values, plus the style properties `display`, `background`,
  `min-height`, `max-height`, `border-spacing`, `table-layout`, `text-indent`,
  `mso-line-height-rule`, `mso-table-lspace` and `mso-table-rspace`. PDF and DOCX ignore the
  legacy table attributes (they follow the same settings written in `style`).
- Images in the editor are inline, so they can sit in a line of text or inside a link
  (`<a><img></a>`). Before, an image in a paragraph was moved out of it, leaving an empty
  paragraph.
- New links get no `target`/`rel` by default unless they are web links made with the link
  dialog (as before: `target="_blank"`); a link keeps the `target` and `rel` it was written
  with. Toolbar colours are saved as `#rrggbb` instead of `rgb(…)`. The empty paragraph that
  TipTap keeps after a final table is no longer saved.
- Docs: "HTML source" and "Supported HTML" in editor.md; settings.md, security.md,
  html-contract.md, editor-extensions.md, troubleshooting.md and development.md updated.
- Development: `frontend/src/schema.js` holds the editor's schema list (shared by the editor
  and `npm run contract`); `frontend/src/html.js` the HTML in/out handling; `npm run build`
  also builds `templates-pro-source.js` (`vite.source.config.js`); new `npm test`. Round-trip
  fixtures for email signatures in `tests/fixtures/signatures/`.

## 0.8.0 — 2026-12-21

- **Image upload in the editor.** The Image dialog has a file field, and image files pasted
  or dropped into the text are uploaded and inserted. The new endpoint
  `templates_pro:upload_image` (in `templates_pro.urls`) accepts PNG, JPEG and GIF,
  recognised by their first bytes, and saves them under a random name in the default
  storage.
- New settings: `UPLOAD_PERMISSION` (who may upload: a permission, default
  `templates_pro.change_documenttemplate`; `None` = any logged-in user; a callable
  `(request) -> bool`; `False` = uploads off), `IMAGE_UPLOAD_TO`
  (`"templates_pro/images/%Y/%m/"`) and `IMAGE_MAX_SIZE` (5 MB).
- New widget option `upload` (default `True`), and the editor config keys `uploadUrl`,
  `imageMaxSize` and `imageTypes`.
- New system checks `templates_pro.E006` (`UPLOAD_PERMISSION`) and `templates_pro.E007`
  (`IMAGE_MAX_SIZE`).

## 0.7.0 — 2026-12-11

- **Fonts in the editor.** A new toolbar item, `fontFamily`, is a list of fonts for the
  selected text. It is in the `full` preset. The list comes from the new
  setting `TEMPLATES_PRO["FONTS"]`: CSS `font-family` values, or
  `{"label": ..., "family": ...}`; `[]` hides the list. The stored markup is
  `<span style="font-family: …">`, which the sanitiser already allowed.
- PDF (Typst) and DOCX now follow `font-family`. Typst uses the first font of the value that
  it has, then the fonts of the theme; `serif`, `sans-serif` and `monospace` become
  Libertinus Serif, Noto Sans and DejaVu Sans Mono. DOCX stores the first font name. Before,
  both ignored the style. Font names are checked and reach Typst only as string literals.
- The `full` toolbar keeps its two rows: Link, Image and Table moved to the start of the
  second row, before Field, to make room for the font list in the first.
- New system check `templates_pro.E005`: an entry of `FONTS` that is not a usable
  `font-family` value.
- Docs: a new page, `docs/editor-extensions.md`, lists the TipTap extensions in the editor
  bundle, the package's own extensions, the other extensions TipTap offers and how far each
  would fit, and the steps to add one.
- Demo: `/docs/` has a search box in the side bar. It looks for the words in every
  Markdown file and lists the matching headings, with the words highlighted.
- Demo: the editor of `/pages/edit/` has the font list (the tutorial's `PAGE_TOOLBAR`).

## 0.6.0 — 2026-12-11

- **`services.render_body` is public API.** It renders compiled template source with a context
  and returns the body, header and footer as HTML fragments, for content shown inside your own
  page or HTML that is not stored in a `DocumentTemplate`. The function itself is unchanged;
  it is now documented in `docs/rendering.md`.
- Docs: a new tutorial, `docs/tutorial-file-pages.md`, with the full code and HTML of a
  feature built on the editor without a database table: a form that saves each page to a
  `<slug>.dtp` file, a list that reopens a stored page for editing, and a page of your own
  that shows it.
- Demo: the tutorial runs as the `pages` app, at `/pages/edit/` and `/pages/view/?page_slug=…`
  ("Pages in files" in the header). The files go to `pages_data/` in the demo folder, and both
  pages link to the tutorial.
- Demo: in `/docs/`, links to the demo's own pages (written as `http://127.0.0.1:8000/…`)
  follow the address the demo is served from, so they also work on another port.

## 0.5.0 — 2026-12-03

- **New command `templates_pro_uninstall`.** Run it before `pip uninstall`: it deletes the
  stored files of generated documents (`--keep-files` leaves them), drops the package's
  tables and removes its content types, permissions, migration records and cache entries.
  It asks for confirmation (`--noinput` skips the question) and refuses to run when another
  app's migrations depend on the package.
- Docs: an "Uninstalling" section in the installation page.

## 0.4.0 — 2026-11-16

**Text direction per paragraph.** Also includes 0.3.2, which was tagged but not published
to PyPI.

- **Text direction per paragraph.** A new toolbar button, `textDirection` (in the `full`
  preset), switches the selected paragraphs between right to left and left to right, using
  TipTap's built-in `setTextDirection` / `unsetTextDirection`. It stores `dir="rtl"`/`"ltr"` on
  paragraphs, headings, lists, list items, quotes and table cells, and the direction wins over
  the first-letter rule in HTML, PDF and DOCX (also inside lists, quotes and cells). The
  compiler now keeps only `ltr`, `rtl` and `auto` as `dir` values.
- Demo: `/editors/` has a Hebrew right-to-left editor with the text direction button.
- Demo: the header link to the documents page reads "Sample Documents", and the page's heading
  "Sample Generated Documents".

## 0.3.2 — 2026-11-16

- Docs: running the demo from PyCharm, for a clone of the repository and for a demo folder
  made by `python -m templates_pro.demo` (`docs/samples.md`); `SETUP.md` mentions the shared
  **Demo server** run configuration.

## 0.3.1 — 2026-11-16

- Docs: `docs/releasing.md`, how to publish a new version to PyPI (not in the README table).
- Demo: removed old logo and favicon backups that shipped in 0.3.0.
- Packaging: the demo is added to real wheels by a build hook (`hatch_build.py`). Before, an
  editable install (`pip install -e .`) also copied it into site-packages, where it went stale.

## 0.3.0 — 2026-11-12

**The demo website ships with pip.**

- Tested on Python 3.14 and Django 6.0 / 6.1 (classifiers, nox and CI matrices). Python 3.14
  needs Django 5.2.8+: Django 4.2 and 5.1 do not run on it.

- Docs: new pages for the admin, the samples and demo, the management commands and
  troubleshooting; "how formatting works" in `docs/formatting.md`; where document data comes
  from in `docs/concepts.md`. `docs/index.md` lists every page in reading order.
- Demo: a documentation page at `/docs/` renders the repository's Markdown files.
- Demo: `python example/run_demo.py` sets up and starts the demo in one command (virtual
  environment, install, migrate, seed on first run, runserver), from any folder.
- Demo in the pip package: `python -m templates_pro.demo` (console script `templates-pro-demo`)
  copies the demo project and its documentation into a folder of its own and runs it. The
  wheel ships `example/` and the docs under `templates_pro/demo/project/`.
- Project URLs on PyPI point at github.com/latingate/django-templates-pro, and README links
  are absolute so they work on the PyPI page (the demo's `/docs/` still opens them in place).
- Removed `docs/SETUP.md`, an outdated copy of `SETUP.md`.

## 0.2.0 — 2026-11-10

**Pure-pip install and right-to-left support.**

- **PDF via Typst by default.** The `typst` wheel bundles the compiler, so PDF output needs no
  system libraries on any OS. The editor's HTML is converted to Typst (tables with header rows
  and merged cells, lists, quotes, colours, images, header/footer blocks, page X of Y). Document
  text only ever becomes Typst string literals.
- **WeasyPrint is now optional:** `pip install "django-templates-pro[weasyprint]"` and
  `TEMPLATES_PRO["PDF_ENGINE"] = "weasyprint"`.
- **Bundled fonts:** Noto Sans and Noto Sans Hebrew (SIL OFL 1.1). New settings
  `TYPST_FONT_PATHS` and `TYPST_IGNORE_SYSTEM_FONTS`.
- **Themes have a Typst style** next to their CSS; project themes add one with
  `THEMES[key]["typst"]` (`docs/rendering.md#themes`).
- **Text direction per template** (`DocumentTemplate.direction`: auto / ltr / rtl, migration
  `0002`). *Auto* is RTL for Hebrew, Arabic, Persian, Urdu… locales. It applies in the editor
  (live), HTML (`dir`), PDF, DOCX (bidi paragraphs, tables, section, complex-script runs) and
  previews. Each paragraph follows its first letter's direction.
- Widget options `direction`, `direction_field`, `locale_field`.
- HTML themes use `text-align: start` and have RTL rules.
- `typst` and `python-docx` are regular dependencies. The `[pdf]`, `[docx]` and `[all]` extras
  are kept but empty.
- **Starter content for pip installs:** the optional app `templates_pro.samples` registers four
  sample template types (`sample_invoice`, `sample_letter`, `sample_order`, `sample_certificate`),
  and `manage.py templates_pro_samples` loads six templates, seven blocks and ten constants
  (`--overwrite` resets them, `--remove` deletes them). Everything has a `sample-` slug; existing
  constants are never changed (`docs/quickstart.md`).
- Demo: Hebrew RTL invoice, Hebrew page footer, an Israeli customer (he_IL, ILS), and a Typst
  style for the project theme.
- Fixed: the demo read sample files with the system code page on Windows (now UTF-8).

## 0.1.0 — 2026-11-10

First release.

- Template types with schemas (`Var`, `Group`, `ListOf`), autodiscovered from `doctemplate_types.py`.
- TipTap 3 editor widget: variables, constants, dynamic values, shared blocks, repeat sections,
  repeated table rows, conditions, per-chip formatting, `{{` picker, live preview.
  Presets `full` / `simple` / `minimal`; skins `default` / `dark` / `paper` / `compact`; custom toolbars.
- Compiler from editor HTML to sandboxed Jinja2 with an allowlist sanitiser.
- Babel formatting for dates, times, numbers, money, percent, text and booleans; locale and currency
  hooks per object.
- Renderers: HTML, PDF (WeasyPrint, running header/footer, page numbers), DOCX (python-docx), TXT.
- Themes: classic, modern, minimal, corporate, none; project themes via settings.
- Admin for templates, blocks ("used by"), constants and generated documents.
- `services.render / render_to_response / generate / preview_document`.
- Safe URL fetcher for PDF/DOCX images; system checks; `templates_pro_validate` command.
- Demo project with five templates, six blocks and sample data.
