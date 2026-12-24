# HTML contract

The editor (`frontend/src/extensions.js`) and the compiler
(`src/templates_pro/core/compiler.py`) agree on this markup. It is what is
stored in `DocumentTemplate.body` and `TemplateBlock.body`, so you can also
generate templates programmatically. See `example/demo/samples/` for full
examples.

| Element | Markup | Compiles to |
|---|---|---|
| Variable | `<span data-tp="var" data-path="invoice.total" data-format='{"kind":"money"}'>Total</span>` | `{{ tp_format(invoice["total"], "…spec…") }}` |
| Constant | `<span data-tp="const" data-key="company_name">Company</span>` | `{{ tp_format(const["company_name"], "…") }}` |
| Dynamic value | `<span data-tp="dynamic" data-key="today" data-format='{"kind":"date","style":"long"}'>Today</span>` | `{{ tp_format(tp_today, "…") }}` |
| Page number | `<span data-tp="dynamic" data-key="page_number">…</span>` | `<span class="tp-page-number"></span>` |
| Block | `<div data-tp="block" data-slug="company-letterhead"></div>` | `{% include "block:company-letterhead" %}` |
| Repeat section | `<div data-tp="repeat" data-path="order.items" data-as="item">…</div>` | `{% for item in tp_iter(order["items"]) %}…{% endfor %}` |
| Repeated row | `<tr data-tp-repeat="invoice.lines" data-tp-as="line">…</tr>` | `{% for line in … %}<tr>…</tr>{% endfor %}` |
| Condition | `<div data-tp="if" data-path="invoice.discount" data-op="gt" data-value="0">…</div>` | `{% if tp_test(invoice["discount"], "gt", "0") %}…{% endif %}` |
| Text direction | `<p dir="rtl">…</p>` (also on `h1`–`h4`, `ul`, `ol`, `li`, `blockquote`, `td`, `th`, `table`, `div`) | kept as is |
| Email HTML | `<table width="600" cellpadding="0" bgcolor="#fff"><tbody><tr><td valign="top" style="padding: 8px">Name<br>Title</td></tr></tbody></table>` | kept as is |

Rules:

- A chip's inner text is only its label. It is ignored when rendering and
  kept for readability.
- `data-format` is a JSON object (see [formatting.md](formatting.md)). Omit it
  to use the schema default.
- Inside a repeat, paths may start with the alias (`line.amount`). Aliases
  must be identifiers, cannot be `const`, `loop` or `tp_*`, and cannot equal a
  schema root.
- Condition operators: `truthy`, `falsy`, `eq`, `ne`, `gt`, `gte`, `lt`,
  `lte`, `contains`. Numeric comparison is used when both sides are numbers.
- `dir` is `ltr` or `rtl` (`auto` is allowed and means no override; other
  values are dropped). It overrides the first-letter rule for the element and
  everything inside it, in HTML, PDF and DOCX. The editor only writes `ltr`
  and `rtl`, and only when the user sets a direction.
- A font is `<span style="font-family: Arial, &quot;Noto Sans&quot;, sans-serif">…</span>`:
  the value of the entry chosen in the editor's font list, kept as written
  ([editor.md](editor.md#fonts)). A span may carry `color` and `font-size` in
  the same `style`.
- Email HTML (the editor's HTML source mode, [editor.md](editor.md#html-source)):
  `style` is kept as written on blocks, cells, tables, rows, images, links and
  the inline formatting (`span`, `strong`, `em`, `u`, `s`). Tables, rows and
  cells keep the legacy attributes `width`, `height`, `align`, `valign`,
  `bgcolor` (and `cellpadding`, `cellspacing`, `border` on `table`); `img` keeps
  `width`, `height` and `border`; `div` stays a `div` (with `style`, `dir`,
  `align`). Text may sit straight in a `td`, `th`, `div`, `li` or the
  document, with no `<p>`: the editor writes it back that way. A table with a
  `<colgroup>` (made by the editor) gets TipTap's computed `min-width`; one
  without keeps having none. Images are inline (they may sit in a `p`, a cell
  or an `a`).
- Anything else is ordinary rich text filtered by the allowlist (see
  [security.md](security.md#4-html-sanitising)).

Use the compiler directly:

```python
from templates_pro.core.compiler import compile_html, sanitize_html

result = compile_html(html, schema=get_type("invoice").schema, blocks={"footer"}, constants={"company_name"})
result.ok, result.errors, result.warnings
result.variables     # {"invoice.total", "invoice.lines[].amount", ...}
result.source        # the Jinja source
```
