# TipTap extensions

The editor is a [TipTap](https://tiptap.dev) 3 editor. In TipTap every feature
is an *extension*: bold text, tables, the undo history and the placeholder
text are all extensions. This page lists:

1. [the TipTap extensions in the editor bundle](#tiptap-extensions-in-the-bundle)
2. [the package's own extensions](#the-packages-own-extensions)
3. [the other extensions TipTap offers](#other-tiptap-extensions), which the
   bundle does not include
4. [what adding one takes](#adding-an-extension)

The lists were checked on 2026-12-11. The bundle is built with TipTap 3.33.1
(`frontend/package-lock.json`); the newest release on npm that day was 3.35.2.
TipTap's own, current catalogue is at
<https://tiptap.dev/docs/editor/extensions/overview>.

## TipTap extensions in the bundle

`frontend/src/schema.js` lists the ones that decide which HTML the editor keeps
(`editor.js` adds Placeholder, BubbleMenu and BraceTrigger; the contract check
`scripts/contract.mjs` uses the same list). "Toolbar item" is the name used in the
widget's `toolbar` option ([editor.md](editor.md#toolbar-items)).

### From StarterKit

`@tiptap/starter-kit` is TipTap's bundle of basic extensions. The editor uses
all of it, with headings limited to levels 1 to 4.

| Extension | What it gives | Toolbar item, or how to use it |
|---|---|---|
| Document, Paragraph, Text | the three required nodes | |
| Heading | headings, levels 1 to 4 | `blockType` |
| Bold, Italic, Underline, Strike | the four basic marks | `bold`, `italic`, `underline`, `strike` |
| Code | inline code | type text between backticks, or Ctrl/Cmd+E |
| CodeBlock | a block of code | `blockType` |
| Blockquote | quotes | `blockquote` |
| BulletList, OrderedList, ListItem | lists, nested too | `bulletList`, `orderedList` |
| ListKeymap | Backspace and Delete behave well inside lists | |
| HorizontalRule | a divider line | `hr` |
| HardBreak | a line break inside a paragraph | Shift+Enter |
| Link | links; typed URLs become links; `mailto:` and `tel:` are allowed; no default `target`/`rel` (a link keeps what was written; the link dialog sets them on new web links) | `link` |
| UndoRedo | the undo history | `undo`, `redo` |
| Dropcursor, Gapcursor | a marker where dragged content will land; a cursor beside a table | |
| TrailingNode | keeps an empty paragraph after a final table or block (left out of the saved HTML) | |

### Added to StarterKit

| Extension | npm package | What it gives | Toolbar item |
|---|---|---|---|
| TextAlign | `@tiptap/extension-text-align` | left, centre, right, justify on paragraphs and headings | `alignLeft`, `alignCenter`, `alignRight`, `alignJustify` |
| TextStyle | `@tiptap/extension-text-style` | the `<span style="…">` that the next three write to | |
| Color | `@tiptap/extension-text-style` | text colour | `color` |
| FontFamily | `@tiptap/extension-text-style` | font ([editor.md](editor.md#fonts)) | `fontFamily` |
| FontSize | `@tiptap/extension-text-style` | font size | `fontSize` |
| Highlight | `@tiptap/extension-highlight` | background highlight, in any colour | `highlight` |
| Image | `@tiptap/extension-image` | images by URL or pasted as a data URI; inline, so they can sit in text and in links | `image` |
| Table, TableHeader, TableCell | `@tiptap/extension-table` | tables with header rows and merged cells; columns are not resizable (used as `TpTable`, `TpTableHeader`, `TpTableCell`, below) | `table` |
| Placeholder | `@tiptap/extensions` | the hint in an empty editor | the widget's `placeholder` option |
| BubbleMenu | `@tiptap/extension-bubble-menu` | the small menu on selected text, in the `minimal` preset only | |

Text direction (`textDirection`) uses the `setTextDirection` and
`unsetTextDirection` commands that TipTap's core provides. The package adds
the `dir` attribute to the block types that may carry it (see the next table).

## The package's own extensions

These are in `frontend/src/extensions.js`. Their HTML is the
[HTML contract](html-contract.md) with the Python compiler.

| Extension | What it is | Toolbar item |
|---|---|---|
| `TpVariable` | a field chip: `<span data-tp="var">` | `variable`, or type `{{` |
| `TpConstant` | a constant chip: `<span data-tp="const">` | `constant` |
| `TpDynamic` | a date, time or page-number chip: `<span data-tp="dynamic">` | `dynamic` |
| `TpBlock` | a shared block, shown as a framed preview: `<div data-tp="block">` | `block` |
| `TpRepeat` | a section repeated for each item of a list: `<div data-tp="repeat">` | `repeat` |
| `TpIf` | a section shown only when a condition holds: `<div data-tp="if">` | `condition` |
| `TpTableRow` | TipTap's TableRow with the repeat attributes: `<tr data-tp-repeat>` | `table` → *Repeat this row for each item…* |
| `TpTable` | TipTap's Table; a table written without a `<colgroup>` is written back without one | `table` |
| `TpTableCell`, `TpTableHeader` | TipTap's cells, keeping the `align` attribute as written | `table` |
| `TpEmailAttrs` | email HTML: `style` as written, the legacy table attributes, `border` on images, and paragraphs marked "bare" (text without a `<p>`) | `source` ([editor.md](editor.md#html-source)) |
| `TpDiv` | a generic `<div>` that stays a `div` | `source` |
| `TpTextDirection` | `dir="rtl"` or `dir="ltr"` on paragraphs, headings, lists, list items, quotes, table cells, tables and `div`s | `textDirection` |
| `BraceTrigger` | opens the picker when the user types `{{` | |

`frontend/src/html.js` handles the HTML on its way in and out of TipTap
(`toEditor`, `fromEditor`: text without a `<p>`, styles as written) and holds the
source mode's helpers (`prettyHTML`, `lostParts`). The source mode's code view is
CodeMirror 6 (`@codemirror/view`, `state`, `language`, `commands` and
`@lezer/html`, all MIT), built into its own file by `vite.source.config.js` and
loaded on first use (`frontend/src/source-view.js`).

## Other TipTap extensions

TipTap offers these too. The bundle does not include them. Every package named
here was on the public npm registry under the MIT licence on the day of the
check, unless the row says otherwise.

"Fits today" tells you how far the rest of the package already supports the
extension's output. Stored HTML passes the sanitiser
([security.md](security.md#4-html-sanitising)), and PDF and DOCX are made by
the package's own converters, so an extension that writes new markup needs
work there as well.

### Text and marks

| Extension | npm package | What it does | Fits today? |
|---|---|---|---|
| Subscript, Superscript | `@tiptap/extension-subscript`, `@tiptap/extension-superscript` | text below or above the baseline | yes: `<sub>` and `<sup>` already pass the sanitiser and both converters render them; only the editor side is missing |
| BackgroundColor | `@tiptap/extension-text-style` | background colour on a text span | mostly: `background-color` is stored, PDF shows it as a highlight, DOCX as a yellow highlight |
| LineHeight | `@tiptap/extension-text-style` | line height | stored and shown in HTML; PDF and DOCX ignore it |
| Typography | `@tiptap/extension-typography` | typographic replacements while typing, such as curly quotes and dashes | yes: it changes only the typed characters |
| Ruby text | not found on npm as `@tiptap/extension-ruby` | annotations above East Asian text | no: `<ruby>` is not an allowed tag |

### Blocks and embeds

| Extension | npm package | What it does | Fits today? |
|---|---|---|---|
| TaskList, TaskItem | `@tiptap/extension-list` | lists with checkboxes | no: the checkboxes are `<input>` elements and `data-` attributes, which the sanitiser removes |
| Details (with DetailsSummary, DetailsContent) | `@tiptap/extension-details` | a block that opens and closes | no: the tags are not allowed, and a printed document cannot fold |
| CodeBlockLowlight | `@tiptap/extension-code-block-lowlight` | code blocks with syntax colours | partly: the code is kept, the colours are not |
| Mathematics | `@tiptap/extension-mathematics` | LaTeX formulas | no: new markup, and formula layout in every output format |
| Emoji | `@tiptap/extension-emoji` | emoji as inline nodes, with a picker | no: new markup; an emoji typed as a character already works where the font has it |
| Mention | `@tiptap/extension-mention` | `@name` with a suggestion list | not needed: the field chips and the `{{` picker do this job |
| TableOfContents | `@tiptap/extension-table-of-contents` | a list of the document's headings | no: the converters would have to build it |
| Youtube, Twitch, Audio | `@tiptap/extension-youtube`, `@tiptap/extension-twitch`, `@tiptap/extension-audio` | embedded players | no: `<iframe>` and media tags are removed, and a PDF cannot play them |

### Editor behaviour

These change how the editor behaves and store nothing new, so the compiler and
the converters need no change.

| Extension | npm package | What it does |
|---|---|---|
| CharacterCount | `@tiptap/extensions` | counts characters and words, and can limit them |
| Focus | `@tiptap/extensions` | a CSS class on the node that holds the cursor |
| Selection | `@tiptap/extensions` | keeps the selection visible when the editor loses focus |
| FloatingMenu | `@tiptap/extension-floating-menu` | a menu on empty lines |
| DragHandle | `@tiptap/extension-drag-handle` | a handle to drag blocks (React and Vue versions exist as `-react` and `-vue-3`) |
| InvisibleCharacters | `@tiptap/extension-invisible-characters` | shows spaces, line breaks and paragraph ends |
| FindAndReplace | `@tiptap/extension-find-and-replace` | search, highlight and replace text |
| FileHandler | `@tiptap/extension-file-handler` | reacts to dropped or pasted files; not needed: the editor uploads pasted and dropped images itself ([editor.md](editor.md#images)) |
| UniqueID | `@tiptap/extension-unique-id` | an ID attribute on every node; the sanitiser would remove the attribute on save |
| Collaboration, CollaborationCaret | `@tiptap/extension-collaboration`, `@tiptap/extension-collaboration-caret` | several people editing at once; needs a sync server |
| Paste handler | not found on npm as `@tiptap/extension-paste-handler` | cleans content pasted from Word, Excel and Google Docs |

TipTap's catalogue also lists platform features, among them AI generation,
comments, tracked changes, document conversion, pages and snapshots. They are
separate TipTap products and are not covered here; see TipTap's site for their
terms.

## Adding an extension

An extension is added to the package, not to a project: the built bundle is
part of the pip package. The steps, with the font list (`fontFamily`) as the
example:

1. **Install it**, when its package is not installed yet:
   `cd frontend && npm install @tiptap/extension-…`. FontFamily needed no
   install: it is in `@tiptap/extension-text-style`.
2. **Load it.** Import it in `frontend/src/schema.js` and add it to the list in
   `schemaExtensions()`. The editor (`editor.js`) and the contract check
   (`frontend/scripts/contract.mjs`) both use that list. An extension that only
   changes how the editor behaves goes in `build()` of `editor.js` instead.
3. **Give it a toolbar item** in `defs` of `buildToolbar()` in `editor.js`, and
   add the item to a preset in `PRESETS` if it should show by default. Data the item
   needs comes from `widgets.editor_config()`; the font list is its `fonts` key.
4. **Decide the stored HTML** and allow exactly that in
   `core/compiler.py` (`ALLOWED_TAGS`, `TAG_ATTRS`, `ALLOWED_STYLE_PROPS`).
   `font-family` was already an allowed style. Describe new markup in
   [html-contract.md](html-contract.md).
5. **Render it** in `core/renderers/typst_pdf.py` and
   `core/renderers/docx.py`. In the Typst converter, anything that becomes code
   goes through a validator; font names are checked and written as string
   literals by `tfont()`.
6. **Test it**: the sanitiser in `tests/test_compiler.py`, the converters next
   to `tests/test_fonts.py`, then
   `npm run build && npm run contract && npm test` and `pytest`.
7. **Document it**: [editor.md](editor.md), this page and the changelog.

[development.md](development.md#editor-bundle) has the build commands.
