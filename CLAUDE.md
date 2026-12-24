# CLAUDE.md — django-templates-pro

Reusable Django app (pip: `django-templates-pro`, import/app label: `templates_pro`).
WYSIWYG document templates: TipTap editor → stored HTML with "chips" → compiled to
sandboxed Jinja2 → rendered to HTML / PDF (Typst; WeasyPrint optional) / DOCX (python-docx) / TXT
(html2text), with right-to-left support. Used by several unrelated Django projects, so keep it
generic: no project-specific code here.

**Hard requirement: `pip install django-templates-pro` must be enough on Windows, macOS and Linux.**
No dependency may need system libraries (that's why WeasyPrint is only an optional engine). Check
any new dependency ships wheels for all three.

Support matrix: **Python 3.10+, Django 4.2+**. Don't use 3.11+ syntax/stdlib
(no `typing.Self`, `tomllib`, `ExceptionGroup`) or Django 5-only APIs (`db_default`,
`GeneratedField`, `Field.choices` callables in migrations). Every module has
`from __future__ import annotations`.

## Rules (read and follow)

- `.claude/rules/planning-rules.md`: plans in `.plans/`, their naming, sections and open-question format.
- `.claude/rules/features-rules.md`: feature docs in `.features/`, kept in sync with the code.
- `.claude/rules/versioning-rules.md`: branches, commits, merges and releases (here the version lives in
  `src/templates_pro/__init__.py` `__version__`; see `docs/releasing.md`).

## Architecture (read before changing anything)

- `core/` is **pure Python, no Django imports**: `schema.py` (Var/Group/ListOf), `compiler.py`
  (HTML → Jinja + sanitiser; **the HTML contract**), `engine.py` (sandbox, plain-data check,
  limits), `formatting.py` (Babel, `direction_for`), `renderers/` (`typst_pdf.py` = default PDF,
  HTML→Typst converter `TypstWriter` + Typst themes; `pdf.py` = optional WeasyPrint; `docx.py`;
  `txt.py`; `html.py`).
- Django layer: `registry.py` (TemplateType/register; projects define types in
  `<app>/doctemplate_types.py`, autodiscovered in `apps.py`), `models.py`, `services.py`
  (public API), `widgets.py`, `forms.py`, `admin.py`, `views.py` (previews), `fetchers.py`,
  `themes.py`, `conf.py` (`settings.TEMPLATES_PRO` dict with defaults), `checks.py`, `signals.py`,
  `uploads.py` (editor image uploads, `UPLOAD_PERMISSION`), `engines.py` (registers the PDF
  renderer chosen by `PDF_ENGINE`, at startup and on setting changes).
- `samples/`: optional app `templates_pro.samples` = starter content for pip users. Sample types
  (`sample_*` keys, dict contexts, no models) + `content/` (manifest, blocks, templates in
  stored-HTML form, `sample-` slugs, logo as a data URI) + `loader.py`; loaded by
  `manage.py templates_pro_samples`. It is an adapted copy of `example/demo/samples/`: when a
  demo sample changes, update the copy too.
- `fonts/`: bundled Noto Sans + Noto Sans Hebrew (OFL, keep `OFL.txt`), always on Typst's font path.
- `frontend/` = editor source (TipTap 3 + Vite, vanilla JS, no framework). The **built** bundle
  is committed in `src/templates_pro/static/templates_pro/editor/`. Consumers never need Node.
  Two builds: `vite.config.js` (the editor) and `vite.source.config.js` (`templates-pro-source.js`,
  the CodeMirror view of the HTML source mode, loaded on first use; IIFE builds cannot split).
- `example/` = demo project; `example/demo/samples/` = sample templates/blocks in stored-HTML form.
  `example/pages/` = the app of `docs/tutorial-file-pages.md`; the code blocks of that page must equal
  its files (`tests/test_demo_pages.py` checks it), so change both together.
  `example/run_demo.py` = one-command setup + runserver. Real wheels also ship `example/` and the
  docs (build hook `hatch_build.py`; not editable installs) for `templates_pro/demo/` (`python -m templates_pro.demo`,
  copies it to a folder and runs it; `DOC_FILES` there must match `hatch_build.py`). So the demo must
  work outside the repository: `docs.py` reads `_docs/` in a copy, `manage.py` adds `src/` only if
  present.

## Invariants — do not break

1. **Users never author Jinja.** Only `compiler.py` emits template syntax. Text is entity-encoded
   (incl. `{` `}`); paths/keys/slugs are regex-validated; specs/values go through
   `jinja_string_literal()`. Variables compile to subscripts (`a["b"]`), never attributes.
2. **Sandbox:** `SafeEnvironment` (ImmutableSandboxedEnvironment) allows attribute access only on
   `LoopContext` and date/time. Don't widen `SAFE_ATTRIBUTE_TYPES` casually.
3. **Plain-data contexts:** `engine.ensure_plain()` rejects ORM objects. `TemplateType.build_context()`
   converts models to dicts. Never pass model instances into the engine.
4. **HTML contract** (`docs/html-contract.md`) is shared by `frontend/src/extensions.js` and
   `core/compiler.py`. Change both together, then run `cd frontend && npm run build && npm run contract`
   and `pytest tests/test_contract.py`. The schema list lives in `frontend/src/schema.js` (shared by
   `editor.js` and `scripts/contract.mjs`). Email HTML (source mode) must round-trip:
   `tests/fixtures/signatures/` → `editor_roundtrip/signatures--*` must equal the source.
5. **URL fetching** for PDF/DOCX goes through `fetchers.safe_url_fetcher` (data:, STATIC, MEDIA,
   allowlisted prefixes only). WeasyPrint ≥68 uses a `URLFetcher` class; `renderers/pdf.py:adapt_fetcher`
   bridges the classic dict-returning function API. Keep both working.
5b. **Typst source:** `TypstWriter` emits document text ONLY via `tstr()` string literals
   (`#"..."`). Anything emitted as code (colours, lengths, spans, widths) goes through the
   validators (`tcolor`, `tlength`, `_span`, `tfont`…). Compiles run in a temp root with only the
   generated file + images. Theme values are developer-provided Typst expressions.
5c. **Direction:** templates resolve "auto" with `formatting.direction_for(locale, direction)`;
   renderers get `RenderInput.direction` = "ltr"/"rtl". Each paragraph follows its first strong
   letter (`typst_pdf.first_strong`) in Typst, DOCX (`w:bidi` on/off, explicit `w:val="0"` in RTL
   docs) and HTML (`unicode-bidi: plaintext`). In bidi DOCX paragraphs jc "left"/"right" are
   logical, so the converter swaps them (verified in LibreOffice). An explicit `dir="ltr|rtl"`
   (editor `textDirection` button, `TpTextDirection` in extensions.js) wins over the first letter,
   for the element and its descendants: `El.dir` in `parse_html` carries it down for Typst/DOCX;
   HTML uses `unicode-bidi: isolate` for `[dir]` (base CSS + editor.css).
6. **Migrations:** released migrations are never edited, only added. Generate with
   `python -c` + `tests.settings` (see below) and check they import on Django 4.2.
7. Blocks are resolved **at render time** (single source of truth). Cache invalidation = version token
   in cache bumped by signals (`services.bump_version`). `generate()` snapshots compiled sources.
8. Formatting never raises; rendering errors are `TemplateRenderError`; never let a bad value crash a document.

## Commands

```bash
pip install -e ".[dev]"            # or -r requirements-dev.txt (no system libraries needed)
pytest                             # whole suite (~200 tests), ~10s
pytest tests/test_compiler.py -q   # compiler/sanitiser
nox                                # py3.10–3.14 × Django 4.2/5.1/5.2/6.0/6.1
ruff check .

cd frontend && npm install
npm run build                      # → src/templates_pro/static/templates_pro/editor/ (commit it)
npm run watch
npm run contract                   # editor round-trip fixtures → tests/fixtures/editor_roundtrip/
npm test                           # self-test of html.js / source mode (node, happy-dom)

cd example && python manage.py migrate && python manage.py seed_demo && python manage.py runserver
# admin / admin; pages: /, /editors/, /my-letter/, /pages/edit/, /docs/, /admin/

# new migration for the package:
DJANGO_SETTINGS_MODULE=tests.settings python -c "import sys;sys.path[:0]=['.','src'];import django;django.setup();from django.core.management import call_command;call_command('makemigrations','templates_pro')"
```

## Conventions

- Public API = `templates_pro.services` (`render`, `render_to_response`, `render_body`, `generate`,
  `preview_document`, `get_constants`), `templates_pro.register/TemplateType/Var/Group/ListOf`, `widgets.TemplateEditorWidget`,
  `core.renderers.register_renderer`, settings keys. Changes there need a CHANGELOG entry and docs.
- User-visible strings in Django code use `gettext_lazy`. The editor UI is English (i18n is a roadmap item).
- Tests: add a test for every bug fix; security-relevant changes need a test in `test_compiler.py` /
  `test_engine.py`. Tests use `tests/testapp/doctemplate_types.py` (types `invoice`, `letter`).
- Docs live in `docs/*.md`; update the relevant page in the same change. `docs/index.md` lists
  them in reading order; the demo serves them at `/docs/` (`example/demo/docs.py` holds the same
  order in `SECTIONS`, and `example/demo/markdown.py` is the converter). Add a new page to both.
  The search box of `/docs/` is `search()` in `example/demo/docs.py`; its result links use the
  anchors of `markdown.sections()`, which must equal the ones `Markdown.convert()` gives.
- Line length 100, ruff rules in `pyproject.toml`.

## Editor notes (frontend/src)

- `extensions.js`: custom nodes (tpVariable/tpConstant/tpDynamic inline atoms, tpBlock atom,
  tpRepeat/tpIf containers, TpTableRow with `repeat`/`as` attrs, `{{` trigger). Node views only
  re-render on attr changes (re-rendering on selection swallowed clicks).
- `editor.js`: `TemplateEditor` (toolbar presets, picker, format popover, dialogs, preview,
  HTML source mode: `toggleSource`, toolbar item `source`, config keys `source`/`sourceViewUrl`).
  Always read/write the document through `html()` / `toEditor()`: `html.js` `fromEditor()` drops
  the `<p data-tp-bare>` wrappers (text without a `<p>` in cells/divs), restores `style` as written
  from `data-tp-style` (ProseMirror sets styles via the CSSOM, which rewrites them: rgb(), longhands,
  unknown props such as `mso-*` dropped) and the trailing empty `<p>` TipTap keeps after a table.
  Popovers are appended to `<body>` and wrapped in a `<div>`. Don't put popover classes on a `<form>`:
  inputs named `style` shadow `form.style` (DOM clobbering).
- Config comes from `widgets.editor_config()` via `json_script`; keep keys in sync.
- Source mode permission: widgets get no request; `SOURCE_PERMISSION` is checked only with
  `widget.request` (`bind_request(form, request)`, `admin.TemplateEditorAdminMixin`).
- Fonts: toolbar item `fontFamily` (TipTap FontFamily) lists `config.fonts`, built by
  `widgets.parse_fonts()` from `TEMPLATES_PRO["FONTS"]` (bad entries: check E005). The stored
  value is a CSS font-family list; `core.renderers.font_families()` splits and validates it for
  Typst (`tfont`, falls back to the theme fonts through `tp-fonts`) and DOCX (`_font_name`).
- `docs/editor-extensions.md` lists the TipTap extensions in the bundle: update it when one is
  added or removed.

## Roadmap / ideas (not done yet)

- Editor UI translations (UI is English; documents can be RTL).
- DOCX: RTL bullet/numbering placement not verified in Word (LibreOffice shows bullets on the left).
- Template versions history / restore (only a version counter today).
- Per-tenant constants (today: one global set + CONSTANTS_PROVIDER(request)).
- Optional inline conditions (today conditions are block-level sections).
