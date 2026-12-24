# Settings reference

All settings live in one dict:

```python
TEMPLATES_PRO = {
    "DEFAULT_CURRENCY": "EUR",
}
```

| Key | Default | Description |
|---|---|---|
| `DEFAULT_LOCALE` | `None` → `LANGUAGE_CODE` | Babel locale for formatting (`en_GB`, `de-de` both accepted) |
| `TIME_ZONE` | `None` → `TIME_ZONE` when `USE_TZ` | zone for dynamic values and aware datetimes |
| `DEFAULT_CURRENCY` | `"USD"` | money currency when neither chip nor `get_currency()` sets one |
| `OUTPUT_FORMATS` | `["html", "pdf", "docx", "txt"]` | formats enabled in this project |
| `DEFAULT_OUTPUT_FORMATS` | `["html", "pdf"]` | pre-ticked for new templates |
| `DEFAULT_THEME` | `"classic"` | theme for new templates |
| `THEMES` | `{}` | extra themes: `{"key": {"label": "...", "css": "static/path.css", "typst": {...}}}` ([rendering.md](rendering.md#themes)) |
| `DEFAULT_PAGE_SIZE` | `"A4"` | `A3`, `A4`, `A5`, `Letter`, `Legal` |
| `PDF_ENGINE` | `"typst"` | `"typst"` (pure pip) or `"weasyprint"` (needs Pango); see [rendering.md](rendering.md#pdf-engines) |
| `TYPST_FONT_PATHS` | `[]` | extra font folders for Typst (the bundled Noto Sans / Noto Sans Hebrew are always available) |
| `TYPST_IGNORE_SYSTEM_FONTS` | `False` | `True` = use only bundled fonts and `TYPST_FONT_PATHS`, for identical output on every machine |
| `DEFAULT_MARGIN` | `"20mm"` | CSS margin shorthand |
| `CONSTANTS_PROVIDER` | `None` | dotted path to `callable(request=None) -> dict`, merged over admin constants |
| `RENDER_TIMEOUT` | `15` | seconds of template execution (not PDF layout) |
| `MAX_OUTPUT_CHARS` | `5_000_000` | rendered HTML size limit |
| `URL_FETCHER` | `None` | dotted path replacing the safe fetcher |
| `ALLOWED_URL_PREFIXES` | `[]` | remote URL prefixes allowed for images (and CSS with WeasyPrint) in PDF/DOCX |
| `PREVIEW_PERMISSION` | `"templates_pro.change_documenttemplate"` | required for preview endpoints (`None` = any logged-in user) |
| `UPLOAD_PERMISSION` | `"templates_pro.change_documenttemplate"` | who may upload images in the editor: a permission, `None` (any logged-in user), a callable `(request) -> bool`, or `False` (uploads off); see [editor.md](editor.md#images) |
| `IMAGE_UPLOAD_TO` | `"templates_pro/images/%Y/%m/"` | strftime path in the default storage for uploaded images |
| `IMAGE_MAX_SIZE` | `5 * 1024 * 1024` | largest image upload, in bytes |
| `SOURCE_PERMISSION` | `"templates_pro.change_documenttemplate"` | who gets the editor's HTML source mode: same values as `UPLOAD_PERMISSION`; `False` = nobody. Checked when the widget knows the request; see [editor.md](editor.md#html-source) |
| `EDITOR` | `{"preset": "full", "skin": "default", "height": 460, "source": None}` | widget defaults; `"source"`: `None` = HTML source mode with the `full` preset only, `True` = every preset, `False` = off |
| `FONTS` | eight entries, from `'Arial, "Noto Sans", "Noto Sans Hebrew", sans-serif'` to `'"Libertinus Serif", Georgia, serif'` | the editor's font list: CSS `font-family` values, or `{"label": ..., "family": ...}`; `[]` hides the list ([editor.md](editor.md#fonts)) |
| `STORAGE` | `None` | `STORAGES` alias for generated files (`None` = default storage) |
| `UPLOAD_TO` | `"templates_pro/generated/%Y/%m/"` | strftime path for generated files |
| `CACHE_ALIAS` | `"default"` | cache used for block/constant version tokens |

## System checks

| ID | Meaning |
|---|---|
| `templates_pro.E001` | a format in `OUTPUT_FORMATS` has no renderer |
| `templates_pro.E002` | `DEFAULT_OUTPUT_FORMATS` lists a disabled format |
| `templates_pro.E003` | a theme's CSS file cannot be found |
| `templates_pro.E004` | `DEFAULT_THEME` is unknown |
| `templates_pro.E005` | an entry of `FONTS` is not a usable `font-family` value |
| `templates_pro.E006` | `UPLOAD_PERMISSION` is not a permission, `None`, a callable or `False` |
| `templates_pro.E007` | `IMAGE_MAX_SIZE` is not a positive number of bytes |
| `templates_pro.E008` | `SOURCE_PERMISSION` is not a permission, `None`, a callable or `False` |
| `templates_pro.W001` | an enabled format's library is not available (e.g. `PDF_ENGINE = "weasyprint"` without Pango) |
| `templates_pro.W002` | no template types are registered |
