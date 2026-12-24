# Plan 001: HTML source view and email-safe HTML (release 0.9.0)

Status: active
Owner: Gal Sarig
Last updated: 2026-12-21

Source brief: `emailsignature/docs/handoff-django-templates-pro-source-view.md` (Email Signature System, plan 001, step 3a).

## Goal

Let a template author switch `TemplateEditorWidget` between the WYSIWYG editor and an HTML source view, edit the raw
HTML, and switch back without losing the HTML that email signatures need: table layouts with legacy attributes,
inline `style`, fixed-size images, and `mailto:`/`tel:` links.

## Scope

- In scope: the `source` toolbar item and the source mode (`frontend/src/editor.js`, `editor.css`, `icons.js`); the widget
  option, the `EDITOR["source"]` setting and `SOURCE_PERMISSION` (`widgets.py`, `conf.py`, `checks.py`); schema extensions
  for email HTML (`frontend/src/extensions.js`); the matching sanitiser rules (`core/compiler.py`); tests, docs, the
  CHANGELOG, the version bump to 0.9.0 and the rebuilt bundle.
- Out of scope: turning existing documents into tables, editor UI translations, any change to Jinja or what users can
  author (invariant 1), and changes to the Typst/DOCX renderers (see Question #3).

## Assumptions

Checked against the code. These correct the brief where it guessed:

- The widget's field is a `<textarea>`, and `TemplateEditor.sync()` writes `getHTML()` into it on every update. In
  source mode the code view writes into the same textarea, so submitting the form always saves what the author sees.
- Tables are already in the schema (`@tiptap/extension-table`, plus `TpTableRow` with `repeat`/`as`). The work is to add
  the legacy attributes, not to add tables.
- The sanitiser already allows `style`, through `clean_style()`: a property allowlist that blocks `url(`, `expression`,
  `javascript:`, `\`, `/*` and `<`/`>`. `href` and `src` go through `clean_url()`. `script`, `iframe`, `object`, `embed`
  and `form` are already dropped together with their content.
- Source mode shows the stored HTML contract (chips: `data-tp` spans and repeat/condition wrappers), never Jinja. A `{{`
  typed in the source stays literal text, and the compiler entity-encodes it.
- A browser's HTML parser never fails. "Can't parse" therefore means "the schema would drop or change something", and
  that is what triggers the warning.
- Research (brief, Part 1), done 2026-12-21, see "Research findings" below: option **B**, build it ourselves.

## Research findings

- npm and GitHub searches ("tiptap source view", "tiptap html source", "tiptap code view",
  "tiptap-extension-source", "tiptap v3 html mode") found no maintained TipTap 3 extension for viewing or editing the
  HTML source. TipTap 3 itself has none (`enableDevTools` is for debugging).
- `in2code/typo3-tiptap` `source.js`: a plugin inside a TYPO3 extension (Composer/TYPO3 packaging, loaded through the
  TYPO3 RTE YAML), not a standalone npm package; not usable with our prebuilt bundle. Verdict: rejected.
- `tiptap-markdown` and similar: Markdown, not HTML source. Verdict: rejected.
- Decision: **B**. The toggle, the HTML in/out handling and the warning are about 400 lines in `editor.js`/`html.js`.
  The code view is CodeMirror 6 (Question #2, answer 3), MIT, from `@codemirror/*` and `@lezer/html`.

## Decisions made while building

- Question #1: the widget option is `request=` (not `user=`), because `SOURCE_PERMISSION` takes the same values as
  `UPLOAD_PERMISSION`, whose callable gets the request. Helpers: `widgets.bind_request(form, request)` and
  `admin.TemplateEditorAdminMixin`.
- Question #2: CodeMirror's lazily loaded file is 334 KB (110 KB gzipped), larger than the 100–150 KB estimate: CodeMirror's
  core alone is most of it. `@codemirror/lang-html` was replaced by the bare `@lezer/html` grammar (it pulled in the CSS
  and JavaScript languages: 478 KB). The main bundle grew by about 10 KB (to 544 KB).
- ProseMirror writes `style` through the CSS object model, which rewrites it in the browser (colours as `rgb()`,
  shorthands, `0px`, unknown properties such as `mso-*` dropped). Styles are therefore carried as written in
  `data-tp-style` and restored by `html.js` `fromEditor()`.
- TipTap wraps text in table cells and `div`s in `<p>` (margins in email): such text is marked "bare" on the way in and
  unwrapped on the way out. TipTap's trailing empty paragraph after a final table is left out of the saved HTML.
- Images became inline (a link around an image was lost before, and an image in a `<p>` was moved out of it).
- Tables written without a `<colgroup>` get none (and no `min-width`); tables made in the editor keep TipTap's.
- Existing documents: the 0.8.0 editor and this one give the same HTML for documents saved by 0.8.0 (checked in Chrome
  against the old bundle), except colours (`#rrggbb` instead of `rgb()`). The demo-sample round-trip fixtures changed:
  the hand-written invoice tables no longer get a `<colgroup>`, and the letterhead logo stays in its `<p>`.

## Open Questions (5)

**Question #1:** How does the widget know whether the current user has `SOURCE_PERMISSION`? A Django widget is rendered without the request, so it cannot see the user. (Today `UPLOAD_PERMISSION` only removes the button when it is `False`; the per-user check happens in the upload view.)
1. Pass the user in: the widget gets an argument `user=` (or `source_allowed=`). The package admin sets it automatically (`ModelAdmin.get_form()` has the request); a plain form sets it in its view. If nothing is passed, the button follows the global setting, the same way uploads work.
2. Read the current request from a thread-local set by a middleware that the project adds. This works without wiring, but it adds a middleware and hidden global state.
3. No per-user check in the widget: `SOURCE_PERMISSION=False` turns the feature off for everyone, and anything else shows the button to everyone who can edit the form (the same as uploads today).
4. Enforce it when saving: a user without the permission cannot save HTML that the editor would not have produced. The button still shows.
Other. Enter your own answer or follow-up question.
Recommendation: 1. It is explicit, needs no wiring in the admin, and degrades to the upload behaviour. The sanitiser always runs on save, so a user who gets the button cannot inject anything unsafe: the permission hides a power-user tool, it is not a security boundary.
Answer: 1

**Question #2:** Which code view should source mode use? Today the editor is one minified file (`templates-pro-editor.js`, about 535 KB, built by Vite as a single IIFE).
1. A plain monospace `<textarea>`: no colours, line numbers or auto-indent; adds about 0 KB.
2. CodeMirror 6 in the main bundle: syntax colours, line numbers, bracket matching and search; adds about 100–150 KB (+20–30%) for every user, including those who never open source mode.
3. CodeMirror 6 as a second file (`templates-pro-source.js`) that the editor loads the first time source mode opens. The IIFE format cannot split code, so this needs a second Vite entry and a small script loader.
Other. Enter your own answer or follow-up question.
Recommendation: 1 now, and 3 in a later release if authors ask for it. Signatures are short, and the bundle stays the same size.
Answer: 3

**Question #3:** How should the Typst PDF and DOCX renderers treat the legacy table attributes (`width`, `align`, `valign`, `bgcolor`)? Today they already read the CSS form from `style` (cell `background-color`, `text-align`, image `width`), but not the attribute form.
1. Keep them in the stored HTML and the HTML output, and ignore them in Typst and DOCX.
2. Map them in Typst and DOCX (`width` to column width, `bgcolor` to cell fill, `align`/`valign` to alignment), with the `style` value winning when both are set.
3. Turn them into the matching `style` when the editor loads them. Every renderer would then understand them, but the round trip would no longer return the author's HTML, and Outlook relies on the attribute form.
Other. Enter your own answer or follow-up question.
Recommendation: 1. Signatures only need HTML output, existing documents carry no risk, and 2 can come in a later release.
Answer: 1

**Question #4:** What happens after the "Some HTML is not supported by the editor and will be removed" warning?
1. Warn, then the author chooses "Continue" (those parts are dropped) or "Back to source".
2. Block: the author must fix the HTML before leaving source mode.
3. Warn, but after "Continue" keep the source text in the field, so a save still holds the full HTML.
Other. Enter your own answer or follow-up question.
Recommendation: 1. It is what the brief asks for and it is predictable. With 3, the editor and the saved field would disagree.
Answer: 1

**Question #5:** How should `div` be handled?
1. Every `div` becomes a real block node (`TpDiv`) that keeps its attributes.
2. Only a `div` with a `style`, `dir` or `align` attribute becomes a node; a bare `div` becomes `p`.
3. Keep today's behaviour (every `div` becomes `p`).
Other. Enter your own answer or follow-up question.
Recommendation: 1. Signatures use bare `div`s for line spacing, and turning them into `p` adds margins in email clients. The existing round-trip fixtures must not change.
Answer: 1

## Steps

1. [done] Research: search npm and GitHub ("tiptap source view", "tiptap html source", "tiptap code view",
   "tiptap-extension-source") and read `in2code/typo3-tiptap` `source.js`. Record each candidate and its verdict in this
   plan, then confirm A or B.
2. [done] Create the branch `feat/html-source-view` from `master`.
3. [done] Schema (`frontend/src/extensions.js`): add a `TpLegacyAttrs` extension built with `addGlobalAttributes`. It covers
   `table`, `tableCell` and `tableHeader` (`width`, `height`, `align`, `valign`, `bgcolor`, `border`, `cellpadding`,
   `cellspacing`), plus `style` on paragraph, heading, link, image and the table nodes. Add Image `width`/`height`, Link
   `target`, and allow `mailto:` and `tel:`. Add `div` and `span` handling as Question #5 decides; check how this
   interacts with TextStyle's `span style`.
4. [done] Sanitiser (`core/compiler.py`): extend `TAG_ATTRS` to match. Validate `bgcolor` as a colour and the numeric
   attributes with a regex, and make sure `clean_url` accepts `tel:`. Keep invariant 4: update `docs/html-contract.md`.
5. [done] Source mode (`frontend/src/editor.js`, `editor.css`, `icons.js`): add the `source` item (`</>`, "HTML source").
   The textarea is LTR and pretty-printed by a small DOM indenter. Every toolbar item except `source`, `preview` and
   `fullscreen` is disabled. The preview reads the source text. Switching back runs `setContent`, compares the
   normalised HTML, and shows the warning as Question #4 decides.
6. [done] Config: add `source` to the `full` preset. Add the widget option `source=`, the `EDITOR["source"]` setting,
   `SOURCE_PERMISSION` (same shape as `UPLOAD_PERMISSION`, with a check in `checks.py`) and a `sourceAllowed` key in
   `editor_config()`.
7. [done] Build: run `cd frontend && npm run build && npm run contract` and commit the bundle.
8. [done] Tests (see Validation).
9. [done] Docs: update `docs/editor.md` (toolbar items, the `source` option, the permission, and a "Supported HTML" section),
   `docs/settings.md`, `docs/security.md`, `docs/html-contract.md` and `docs/editor-extensions.md`. Add a CHANGELOG
   entry, write the feature doc `.features/001-<date>-html-source-view.md`, and bump `__version__` in `src/templates_pro/__init__.py` to 0.9.0.

## Validation

- Editor round-trip fixtures in `tests/fixtures/editor_roundtrip/`: a 2-column signature with a logo, a signature with
  social icons and `mailto:`/`tel:` links, and a Hebrew RTL signature. Each must come back identical after
  normalisation (`pytest tests/test_contract.py`).
- `tests/test_compiler.py`: one test per XSS vector. These cover `on*` handlers; `javascript:`/`vbscript:` in `href` and
  `src`, including entity-encoded and whitespace-split forms; `expression(` and `url(javascript:` in `style`; and
  injection through `bgcolor` and `width`.
- Widget tests: the `source` item follows the preset, the option and the permission. A form POST in source mode keeps
  the source HTML.
- The existing fixtures and render output are unchanged. `pytest`, `ruff check .` and `nox` pass.
- Manual: Chrome, Edge and Firefox, in the plain admin, a plain form (the demo `/editors/` page) and under
  django-unfold. Done so far: Chrome (headless, driven over the DevTools protocol) on the demo `/editors/` page. Still
  open: Edge, Firefox (not installed on this machine), the admin by eye, and django-unfold (not in the demo).

## Risks

- Widening the attribute allowlist could open an XSS path. Mitigation: validate each attribute and add the tests above.
- New schema attributes could change `getHTML()` for existing templates, which would break the current round-trip
  fixtures. Mitigation: the fixtures must stay byte-identical.
- A `div` node could clash with `TpRepeat`/`TpIf`, which are also block wrappers. Mitigation: give it a lower parse
  priority than the `data-tp` wrappers.
- Unfold's CSS could override the toolbar or textarea styles. Mitigation: check it by hand and scope the styles under
  `.tp-editor`.

## Rollout Order

1. Merge the branch after approval. 2. Release 0.9.0 to PyPI only after the owner approves (`docs/releasing.md`).
3. In `emailsignature`: bump the pin, enable `source` on the signature widget, and run its round-trip test.

## Rollback

- Consumers pin back to 0.8.0. No migration is involved, so nothing in the database changes. Templates saved with the
  new attributes still render on 0.8.0; the 0.8.0 sanitiser drops the unknown attributes.
- In the package: revert the merge commit and release 0.9.1 if 0.9.0 is already on PyPI.
