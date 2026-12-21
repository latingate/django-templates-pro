# The editor

The editor is a [TipTap](https://tiptap.dev) 3 bundle shipped prebuilt in
`templates_pro/static/templates_pro/editor/`. Projects need no Node toolchain.
It is exposed as a normal Django form widget.

## In the admin

The `DocumentTemplate` and `TemplateBlock` admins already use it. In the
template form the picker follows the **Template type** select. In the block
form it follows the **Template types** checkboxes (all types when none are
ticked).

## In your own forms

```python
from django import forms
from templates_pro.widgets import TemplateEditorWidget

class LetterForm(forms.Form):
    body = forms.CharField(widget=TemplateEditorWidget(
        template_type="customer_letter",    # fixed type...
        # type_field="template_type",       # ...or follow another field of this form
        preset="simple",
        skin="paper",
        height=480,
        placeholder="Write your letter…",
    ))
```

```django
<head>{{ form.media }}</head>
<form method="post">{% csrf_token %}{{ form }}</form>
```

Always validate submitted HTML on the server. `DocumentTemplate.full_clean()`
does this. For your own storage, use
`templates_pro.core.compiler.compile_html(body, schema=...)` and check
`.errors` (the demo's `LetterForm.clean_body` shows how).

### Widget options

| Option | Values | |
|---|---|---|
| `preset` | `full` (default), `simple`, `minimal` | toolbar richness |
| `skin` | `default`, `dark`, `paper`, `compact` | look |
| `template_type` | type key | fixed set of variables |
| `type_field` | form field name | variables follow that field's value |
| `types_field` | form field name | multi-select of types (blocks) |
| `toolbar` | list of item names | overrides the preset |
| `height` | px | minimum height |
| `preview` | `True` / `False` | Preview button (needs `templates_pro.urls`) |
| `upload` | `True` (default) / `False` | image upload, paste and drop ([Images](#images)) |
| `placeholder` | text | empty-editor hint |
| `direction` | `"auto"` (default), `"ltr"`, `"rtl"` | text direction; *auto* follows the locale |
| `direction_field` | form field name | direction follows that field (the admin uses `direction`) |
| `locale_field` | form field name | locale used when direction is *auto* (the admin uses `locale`) |

Project-wide defaults go in `TEMPLATES_PRO["EDITOR"]`, e.g.
`{"preset": "simple", "skin": "paper", "height": 500}`.

### Toolbar items

`undo redo blockType fontFamily fontSize bold italic underline strike color highlight
clear alignLeft alignCenter alignRight alignJustify textDirection bulletList orderedList
blockquote hr link image table variable constant dynamic block repeat
condition insert preview fullscreen`

Separators: `"|"` starts a new group, `"/"` starts a new row, and `">"`
right-aligns the rest.

```python
TemplateEditorWidget(toolbar=["bold", "italic", "|", "variable", "dynamic", ">", "preview"])
```

The items are TipTap extensions. [editor-extensions.md](editor-extensions.md)
lists the ones in the editor and the other extensions TipTap offers.

## Using it (end users)

- **Insert data**: click **Field**, **Constant**, **Date & time** or **Block**, or type
  `{{` anywhere. The picker has search, tabs (Tab / Shift+Tab), arrow keys,
  Enter and Esc.
- **Format a chip**: click it. The popover shows options for the chip's type
  with live examples, an "if empty, show" fallback and **Remove**.
- **Repeat**: select paragraphs → **Repeat**, or pick a *list* in the picker.
  For tables use **Table → Repeat this row for each item…**. Inside a
  repeat, the picker lists the current item's fields first.
- **Condition**: select content → **Condition**.
- **Blocks** appear as framed previews; **Change** swaps the block, **Remove**
  removes it. Edit block content under *Admin → Blocks*.
- **Images**: click **Image** and upload a file or give a URL, or paste or drop an
  image into the text ([Images](#images)).
- **Preview** renders the unsaved content with sample data as HTML, PDF or TXT.
- Problems such as unknown fields or missing blocks are shown in red, and the
  status bar counts them.

## Images

The **Image** button asks for a URL, alt text and an optional width. When
`templates_pro.urls` is included, the dialog also has a file field, and an
image file pasted or dropped into the text is uploaded and inserted where it
lands.

- Uploads accept PNG, JPEG and GIF, the formats that HTML, PDF and DOCX can all
  show. The server reads the first bytes of the file and refuses anything else,
  whatever the file is called. SVG is refused because it can carry scripts, and
  WebP because DOCX cannot embed it.
- Files go to Django's default storage, under `IMAGE_UPLOAD_TO`
  (`templates_pro/images/%Y/%m/`), with a random name, and the editor stores
  the storage's URL. The PDF and DOCX renderers read `MEDIA_URL` files through
  that storage. If your storage gives absolute URLs (S3, a CDN), add their
  prefix to `ALLOWED_URL_PREFIXES` so PDF and DOCX can load them.
- The size limit is `IMAGE_MAX_SIZE` (5 MB).
- Who may upload is `UPLOAD_PERMISSION`:

| Value | Who may upload |
|---|---|
| `"templates_pro.change_documenttemplate"` (default) | users with that permission |
| any other `"app_label.codename"` | users with that permission |
| `None` | any logged-in user |
| a callable `(request) -> bool` | your own rule; it is called only for logged-in users |
| `False` | nobody: no endpoint, and the editor shows no upload controls |

```python
def can_upload(request):
    return request.user.groups.filter(name="Editors").exists()

TEMPLATES_PRO = {"UPLOAD_PERMISSION": can_upload}
```

The editor hides the upload controls only when uploads are off or
`upload=False` is passed to the widget. A user who is refused sees the
server's message. Uploaded files are not deleted when they are removed from a
template.

## Fonts

The **Font** list (`fontFamily`, in the `full` preset) sets the font of the
selected text. For another preset or your own toolbar, name the item in
`toolbar`. Its first entry, *Font*, removes the choice, and
the text goes back to the font of the theme.

The list comes from `TEMPLATES_PRO["FONTS"]`. An entry is a CSS `font-family`
value, and its first name is the label in the list. Use a dict to give the
label yourself:

```python
TEMPLATES_PRO = {
    "FONTS": [
        'Inter, "Noto Sans", sans-serif',
        '"Times New Roman", "Libertinus Serif", serif',
        {"label": "Brand headings", "family": '"Source Serif 4", Georgia, serif'},
    ],
}
```

The default list has Arial, Times New Roman, Georgia, Verdana, Tahoma,
Courier New, Noto Sans and Libertinus Serif. `"FONTS": []` hides the list.

A font name may hold letters, digits, spaces, `.`, `-` and `_`, and an entry
may hold up to eight names. `manage.py check` reports an entry that breaks
these rules (`templates_pro.E005`), and the editor leaves it out.

The names after the first are the fallbacks, and they matter, because each
output looks for the fonts in a different place:

| Output | Which font is used |
|---|---|
| The editor, HTML output | the first font of the entry that the reader's browser has |
| PDF (Typst) | the first font of the entry that Typst has, then the fonts of the theme |
| PDF (WeasyPrint) | the first font of the entry that is installed on the server |
| DOCX | the first font of the entry is written to the file; Word replaces it on a computer that does not have it |

Typst always has Noto Sans, Noto Sans Hebrew, Libertinus Serif and DejaVu
Sans Mono. It also has the fonts installed on the server (unless
`TYPST_IGNORE_SYSTEM_FONTS` is on) and the fonts in `TYPST_FONT_PATHS`. So
"Arial" gives Arial in a PDF made on Windows, and the next font of the entry
on a Linux server without Arial. For the same PDF on every machine, choose
Noto Sans or Libertinus Serif, or put the font files in a folder named in
`TYPST_FONT_PATHS`.

The generic names become real fonts where the output needs one: `serif`,
`sans-serif` and `monospace` are Libertinus Serif, Noto Sans and DejaVu Sans
Mono in a Typst PDF, and Times New Roman, Arial and Courier New in DOCX.

A letter that the chosen font does not have is taken from the next font, so
Hebrew text set in a Latin-only font is still readable in a PDF.

## Right-to-left (Hebrew, Arabic…)

The writing surface follows the document's direction: set the template's
*Text direction* to *Right to left*, or leave it on *Auto* with a Hebrew or
Arabic *Locale*. The editor flips at once when either field changes, and the
status bar shows "Right to left". For your own forms:

```python
TemplateEditorWidget(template_type="customer_letter", direction="rtl")
# or follow fields of the same form:
TemplateEditorWidget(type_field="kind", direction_field="direction", locale_field="locale")
```

Each paragraph takes the direction of its first letter, exactly as in the
rendered documents; chips (field labels) don't count. The editor's own
toolbar, menus and popovers stay left-to-right and in English.

**Text direction button** (`textDirection`, in the `full` preset after the
alignment buttons): switches the selected paragraphs between right to left
and left to right, for a line whose first letter gives the wrong direction,
such as a Hebrew sentence that starts with "PDF". It is highlighted when the
paragraph has its own direction. Switching back to the direction the first
letter gives removes the override. It uses TipTap's built-in
`setTextDirection` / `unsetTextDirection` commands and stores `dir="rtl"` or
`dir="ltr"` on the paragraph, heading, list, list item, quote or table cell
([html-contract.md](html-contract.md)). The `/editors/` page of the demo has a
Hebrew example.

## Styling

Every colour is a CSS custom property, so you can restyle the editor without
rebuilding:

```css
.tp-skin-default { --tp-accent: #0f766e; --tp-var: #ccfbf1; --tp-var-fg: #115e59; }
.tp-editor { --tp-doc-font: "Inter", sans-serif; }
```

Main classes: `.tp-editor`, `.tp-toolbar`, `.tp-surface`, `.tp-chip--var|const|dynamic`,
`.tp-blocknode`, `.tp-section--repeat|if`, `.tp-pop` (popovers are appended
to `<body>`), `.tp-modal`.

## JavaScript API

The bundle defines `window.TemplatesPro` and auto-initialises every
`[data-tp-editor]` element, including ones added later (admin inlines, HTMX):

```js
const root = document.querySelector('[data-tp-editor]')
const ed = TemplatesPro.get(root)        // TemplateEditor instance
ed.editor                                 // the TipTap Editor
ed.editor.getHTML()
ed.openPicker({ tab: 'fields' })

// Initialise manually with your own config (see widgets.editor_config()):
TemplatesPro.init(element, config)
```

The textarea inside the root always holds the current HTML, so normal form
submission works.
