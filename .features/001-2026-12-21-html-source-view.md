# Feature: HTML source view in the editor

Plan: `.plans/001-2026-12-21-html-source-view.md` · Since 0.9.0 · User docs: `docs/editor.md` ("HTML source")

## What it does

The toolbar item `source` (`</>`, tooltip "HTML source") switches a `TemplateEditorWidget` between the
WYSIWYG editor and the document's HTML, and back.

- **Entering source mode:** the editor area is replaced by a code view of the stored HTML
  (`TemplateEditor.html()`), indented by `html.js` `prettyHTML()`. Line breaks are added only
  between blocks; inline content stays on one line as it was, so indenting never changes the
  document. Every toolbar item except `source`, `preview` and `fullscreen` is disabled; the
  `source` button is shown active.
- **The code view** is CodeMirror 6 (HTML highlighting from `@lezer/html`, line numbers, history,
  bracket matching, Tab indents), in its own file `templates-pro-source.js` (global
  `TemplatesProSource`, built by `frontend/vite.source.config.js`, about 334 KB / 110 KB gzipped).
  The editor loads it with a `<script>` the first time source mode is opened (URL: config key
  `sourceViewUrl`, from `static()`, so hashed static names work). If it cannot be loaded, a plain
  monospace `<textarea>` is used.
- **The form field** (`<textarea hidden>` of the widget) always holds what the code view shows
  (`sync()` → `currentHTML()`), on every change. Saving the form in source mode saves that HTML;
  the server sanitises it on save as always. *Preview* sends the same HTML.
- **Template parts** appear in their stored form (html-contract.md): `<span data-tp="var" …>`,
  `<div data-tp="repeat" …>` and so on. Never Jinja; `{{ }}` typed in the source is text.
- **Direction:** the code view is always LTR (`dir="ltr"`, `direction: ltr`), also in an RTL editor.
- **Leaving source mode:** the HTML goes through `toEditor()` and `setContent(…, { emitUpdate: false })`.
  `lostParts(source, html())` lists what the editor would remove: elements (`<font>`), attributes
  (`class on <p>`), style properties (`mso-foo in the style of <td>`), and "some text" when the text
  differs (whitespace ignored). Rewrites are not reported: `b`→`strong`, `i`→`em`, `strike`/`del`→`s`,
  `thead`/`tfoot`/`tbody`/`colgroup`/`col` wrappers. When something would be lost, a dialog
  "Some HTML is not supported by the editor" lists up to 12 items with **Back to source** (stay,
  the field keeps the source) and **Remove and continue** (the editor's version is kept). A click
  outside the dialog or Escape counts as Back to source.
- The status bar shows "HTML source: press </> again to go back to the editor".

## Who gets it

- `config.source` (bool, from `widgets.source_allowed()`) decides whether the item is shown;
  `editor.js` `toolbarItems()` removes it when false and adds it (before `preview`) when true but
  missing from the preset or `toolbar` list.
- `source_allowed(source, preset, request)`: `SOURCE_PERMISSION = False` → off. Otherwise the widget
  option `source` (`True`/`False`), else `TEMPLATES_PRO["EDITOR"]["source"]`, else on only for the
  `full` preset. With a request, its user must pass `SOURCE_PERMISSION` (`uploads.check_permission`:
  a permission string, `None` = any logged-in user, a callable `(request) -> bool`). Without a
  request the setting alone decides.
- Widgets are drawn without the request. It reaches them through `TemplateEditorWidget(request=…)`,
  `widgets.bind_request(form, request)` (sets `widget.request` on the form instance's fields; the
  class-level widget is not touched), or `admin.TemplateEditorAdminMixin` (its `get_form()` returns
  a subclass that calls `bind_request`), which `DocumentTemplateAdmin` and `TemplateBlockAdmin` use.
- `SOURCE_PERMISSION` defaults to `"templates_pro.change_documenttemplate"`; system check
  `templates_pro.E008` validates it. The permission is not a security boundary: HTML from source
  mode goes through the same sanitiser as any other.

## Files

- `frontend/src/editor.js`: `toggleSource`, `enterSource`, `leaveSource`, `setToolbarForSource`,
  `html()`, `currentHTML()`, `toolbarItems()`, `loadSourceView()`; `dialog()` gained `message` and
  `cancelLabel`, and resolves `null` when the popover is closed by a click outside.
- `frontend/src/html.js`: `prettyHTML`, `lostParts` (and `toEditor`/`fromEditor`, see
  `001-2026-12-21-email-html.md`).
- `frontend/src/source-view.js`, `frontend/vite.source.config.js`; `icons.js` `source`; `editor.css`
  `.tp-source*`, `.tp-editor--source`, `.tp-dialog__message`.
- `src/templates_pro/widgets.py` (`source`, `request` options, `source_allowed`, `bind_request`,
  `SOURCE_JS`, config keys `source`, `sourceViewUrl`), `conf.py` (`SOURCE_PERMISSION`,
  `EDITOR["source"]`), `uploads.py` (`check_permission`), `admin.py`
  (`TemplateEditorAdminMixin`), `checks.py` (E008).

## Tests

- `frontend/scripts/selftest.mjs` (`npm test`): pretty-printing, `lostParts`, `toolbarItems`.
- `tests/test_source_view.py`: `source_allowed` matrix, permission per user, `bind_request`, the
  admin passing the request, a POST of source HTML saving it unchanged, E008.
- Checked by hand in Chrome (headless, real browser): toggling, the disabled toolbar, the
  warning and both of its buttons, the field in source mode, and that documents saved by 0.8.0
  come back the same (only colours now `#rrggbb`).
