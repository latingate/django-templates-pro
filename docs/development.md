# Development

## Layout

```
src/templates_pro/
  core/              # pure Python; no Django imports
    schema.py        #   Var / Group / ListOf, sample data, schema JSON for the editor
    compiler.py      #   editor HTML -> Jinja (+ sanitiser), the HTML contract
    engine.py        #   sandboxed environment, plain-data check, limits
    formatting.py    #   Babel formatting + condition tests
    renderers/       #   html, typst_pdf (default PDF), pdf (WeasyPrint, optional),
                     #   docx (python-docx), txt (html2text)
  registry.py        # TemplateType + register()
  models.py          # SiteConstant, TemplateBlock, DocumentTemplate, GeneratedDocument
  services.py        # public API: render / render_to_response / generate / preview
  engines.py         # registers the PDF renderer chosen by PDF_ENGINE
  widgets.py forms.py admin.py views.py urls.py checks.py fetchers.py themes.py conf.py
  samples/           # optional app: sample types + starter content (templates_pro_samples)
  fonts/             # bundled Noto Sans + Noto Sans Hebrew (SIL OFL 1.1) for Typst
  static/templates_pro/editor/   # BUILT editor bundle (committed)
  static/templates_pro/themes/   # document themes
frontend/            # editor source (TipTap 3, Vite)
example/             # demo project + sample templates/blocks (demo/samples/)
tests/               # pytest-django
docs/
```

## Python

```bash
pip install -e ".[dev]"        # or: pip install -r requirements-dev.txt
pytest                       # about 200 tests, about 10 s
nox                          # Python 3.10–3.14 × Django 4.2 / 5.1 / 5.2 / 6.0 / 6.1
ruff check .
```

## Editor bundle

```bash
cd frontend
npm install
npm run build        # writes src/templates_pro/static/templates_pro/editor/
                     # (templates-pro-editor.js/.css, and templates-pro-source.js:
                     # the source mode's CodeMirror view, a second build)
npm run watch        # rebuild the editor on change (unminified, with source maps)
npm run contract     # re-generate tests/fixtures/editor_roundtrip/
npm test             # self-test of html.js and the source mode's toolbar
```

Commit the built bundle. It ships inside the wheel, so projects never need
Node. After changing node markup in `extensions.js` or the compiler, run
`npm run contract` and `pytest tests/test_contract.py`: these check that
what the real editor emits compiles identically, and that the email
signatures of `tests/fixtures/signatures/` come back from the editor and the
sanitiser unchanged. To add a signature fixture, put its HTML there and run
`npm run contract`.

## Checking PDF and DOCX output by eye

Tests check structure (e.g. RTL markers in DOCX XML); looking is still worth
it after changing a renderer or theme. Render the demo documents
(`/doc/<slug>/<pk>.pdf`), rasterise them with `pdftoppm -png`, and convert
DOCX with `soffice --headless --convert-to pdf` (LibreOffice) to see Word
output.

To try a Typst change quickly, print the generated source:

```python
from pathlib import Path
from templates_pro.core.renderers import RenderInput
from templates_pro.core.renderers.typst_pdf import TypstPdfRenderer
print(TypstPdfRenderer().build_source(RenderInput(body_html="<p>שלום</p>", direction="rtl", lang="he"), Path("/tmp")))
```

Try changes in the demo:

```bash
cd example && python manage.py runserver
```

## Releasing

See [releasing.md](releasing.md): version, changelog, checks, build, smoke test, tag,
upload to PyPI and the GitHub release.
