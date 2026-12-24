// HTML helpers of the editor: what goes in and out of TipTap, and the source mode.
//
// TipTap needs a block (a <p>) around text. Email HTML often has none: text sits straight
// in a <td>, a <div> or the document. `toEditor` puts such text in <p data-tp-bare>
// before TipTap parses it, and `fromEditor` takes those <p>s away again from TipTap's
// output, so the HTML comes back as it was written. `fromEditor` also restores the
// `style` attributes as written (data-tp-style, see extensions.js TpEmailAttrs).

// Elements that are blocks for this purpose; anything else is inline content.
const BLOCK_TAGS = new Set([
  'ADDRESS', 'ARTICLE', 'ASIDE', 'BLOCKQUOTE', 'CAPTION', 'CENTER', 'COL', 'COLGROUP', 'DD', 'DETAILS',
  'DIV', 'DL', 'DT', 'FIELDSET', 'FIGCAPTION', 'FIGURE', 'FOOTER', 'FORM', 'H1', 'H2', 'H3', 'H4', 'H5',
  'H6', 'HEADER', 'HR', 'LI', 'MAIN', 'NAV', 'OL', 'P', 'PRE', 'SECTION', 'TABLE', 'TBODY', 'TD', 'TFOOT',
  'TH', 'THEAD', 'TR', 'UL', 'SCRIPT', 'STYLE', 'TEMPLATE', 'NOSCRIPT', 'IFRAME', 'OBJECT', 'EMBED',
])
// Containers whose content TipTap must see as blocks.
const CONTAINER_TAGS = new Set(['TD', 'TH', 'DIV', 'LI', 'BLOCKQUOTE'])

const isBlock = (n) => n.nodeType === 1 && BLOCK_TAGS.has(n.tagName)
const isBlank = (n) => n.nodeType === 8 || (n.nodeType === 3 && !n.data.trim())

function parse(html) {
  const doc = new DOMParser().parseFromString(`<!DOCTYPE html><html><body>${html || ''}</body></html>`, 'text/html')
  return doc.body
}

function wrapRuns(container) {
  const kids = [...container.childNodes]
  // A container of blocks only (or empty) needs nothing.
  if (!kids.some((n) => !isBlock(n) && !isBlank(n))) return
  let run = []
  const flush = () => {
    if (run.some((n) => !isBlank(n))) {
      const p = container.ownerDocument.createElement('p')
      p.setAttribute('data-tp-bare', '')
      run[0].before(p)
      p.append(...run)
    }
    run = []
  }
  for (const n of kids) {
    if (isBlock(n)) flush()
    else run.push(n)
  }
  flush()
}

/** HTML for TipTap: text without a block of its own goes in <p data-tp-bare>. */
export function toEditor(html) {
  if (!html) return html
  const body = parse(html)
  wrapRuns(body)
  for (const el of body.querySelectorAll('*')) {
    if (!CONTAINER_TAGS.has(el.tagName)) continue
    if (el.tagName === 'DIV' && el.getAttribute('data-tp') === 'block') continue
    wrapRuns(el)
  }
  return body.innerHTML
}

// Style properties the editor's own attributes write (text alignment, the font and colour
// of the toolbar, a table's min-width): they come from `style`, the rest as written.
const OWNED_PROPS = new Set(['text-align', 'color', 'font-family', 'font-size', 'min-width'])

const styleDecls = (style) => (style || '').split(';').map((d) => {
  const i = d.indexOf(':')
  return i < 0 ? null : [d.slice(0, i).trim().toLowerCase(), d.slice(i + 1).trim()]
}).filter((d) => d && d[0] && d[1])

// Browsers write colours set through the CSS object model as rgb(); the toolbar's colours
// are #rrggbb, so they are written back that way.
const hex = (n) => Number(n).toString(16).padStart(2, '0')
const rgbToHex = (v) => v.replace(/rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)/gi, (m, r, g, b) => `#${hex(r)}${hex(g)}${hex(b)}`)
const joinDecls = (decls) => decls.map(([p, v]) => `${p}: ${v}`).join('; ')

// TipTap keeps an empty paragraph after a table or <div> at the end of the document, so
// there is a place to type after it. It is not part of the document.
const TRAILING_P = /(<\/(?:table|div)>)<p><\/p>$/

/** HTML from TipTap: without the <p data-tp-bare> wrappers, with styles as written. */
export function fromEditor(html) {
  if (html) html = html.replace(TRAILING_P, '$1')
  if (!html || !/data-tp-bare|data-tp-style|rgb\(/.test(html)) return html
  const body = parse(html)
  for (const el of body.querySelectorAll('[style]')) {
    const css = styleDecls(el.getAttribute('style')).map(([p, v]) => [p, rgbToHex(v)])
    if (!el.hasAttribute('data-tp-style')) {
      if (/rgb\(/i.test(el.getAttribute('style'))) el.setAttribute('style', joinDecls(css))
      continue
    }
    const written = styleDecls(el.getAttribute('data-tp-style'))
    const own = new Set(written.map(([p]) => p))
    const added = css.filter(([p]) => OWNED_PROPS.has(p) && !own.has(p))
    el.setAttribute('style', joinDecls([...added, ...written]))
    el.removeAttribute('data-tp-style')
  }
  for (const p of body.querySelectorAll('p[data-tp-bare]')) p.replaceWith(...p.childNodes)
  return body.innerHTML
}

// ------------------------------------------------------------------ pretty-print
const VOID_TAGS = new Set(['AREA', 'BASE', 'BR', 'COL', 'EMBED', 'HR', 'IMG', 'INPUT', 'LINK', 'META', 'SOURCE', 'TRACK', 'WBR'])

const escText = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/\u00a0/g, '&nbsp;')
const escAttr = (s) => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/\u00a0/g, '&nbsp;')

function openTag(el) {
  const attrs = [...el.attributes].map((a) => (a.value === '' && a.name.startsWith('data-') ? ` ${a.name}` : ` ${a.name}="${escAttr(a.value)}"`))
  return `<${el.tagName.toLowerCase()}${attrs.join('')}>`
}

function inline(n) {
  if (n.nodeType === 3) return escText(n.data)
  if (n.nodeType === 8) return `<!--${n.data}-->`
  if (n.nodeType !== 1) return ''
  if (VOID_TAGS.has(n.tagName)) return openTag(n)
  return `${openTag(n)}${[...n.childNodes].map(inline).join('')}</${n.tagName.toLowerCase()}>`
}

/**
 * Indent HTML for the source view. Line breaks are only added between blocks, where
 * whitespace does not show; inline content (a paragraph, a cell's text) stays on one
 * line exactly as it was, so pretty-printing never changes what the document shows.
 */
export function prettyHTML(html, unit = '  ') {
  const lines = []
  const walk = (parent, depth) => {
    for (const n of parent.childNodes) {
      if (isBlank(n) && n.nodeType === 3) continue
      const pad = unit.repeat(depth)
      if (n.nodeType === 1 && isBlock(n) && !VOID_TAGS.has(n.tagName) && n.tagName !== 'PRE') {
        const kids = [...n.childNodes]
        const hasBlocks = kids.some(isBlock)
        const onlyBlocks = kids.every((k) => isBlock(k) || isBlank(k))
        if (hasBlocks && onlyBlocks) {
          lines.push(pad + openTag(n))
          walk(n, depth + 1)
          lines.push(`${pad}</${n.tagName.toLowerCase()}>`)
        } else {
          lines.push(pad + inline(n))
        }
      } else {
        lines.push(pad + inline(n))
      }
    }
  }
  const body = parse(html)
  // Inline content at the top level (no block around it) stays on one line too.
  if ([...body.childNodes].some((n) => !isBlock(n) && !isBlank(n))) return (html || '').trim()
  walk(body, 0)
  return lines.join('\n')
}

// ------------------------------------------------------------------ what was lost
const decls = (style) => (style || '').split(';').map((d) => d.split(':')[0].trim().toLowerCase()).filter(Boolean)
// Wrappers the editor merges or adds by itself: not the author's content.
const IGNORED_TAGS = new Set(['tbody', 'thead', 'tfoot', 'colgroup', 'col', 'html', 'head', 'body'])
// Tags the editor writes in their usual form: <b> comes back as <strong>, and so on.
const SAME_AS = { b: 'strong', i: 'em', strike: 's', del: 's' }

function inventory(html) {
  const counts = new Map()
  const add = (key) => counts.set(key, (counts.get(key) || 0) + 1)
  const body = parse(html)
  for (const el of body.querySelectorAll('*')) {
    const raw = el.tagName.toLowerCase()
    if (IGNORED_TAGS.has(raw)) continue
    const tag = SAME_AS[raw] || raw
    add(`<${tag}>`)
    for (const a of el.attributes) {
      if (a.name === 'style') for (const p of decls(a.value)) add(`${p} in the style of <${tag}>`)
      else if (!a.name.startsWith('data-tp-bare')) add(`${a.name} on <${tag}>`)
    }
  }
  return { counts, text: (body.textContent || '').replace(/\s+/g, '') }
}

/**
 * What of `before` is missing from `after`: elements, attributes and style properties
 * (as readable labels), and whether the text changed. Things the editor adds are not
 * reported; only what the author would lose.
 */
export function lostParts(before, after) {
  const a = inventory(before)
  const b = inventory(after)
  const lost = []
  for (const [key, n] of a.counts) {
    const m = b.counts.get(key) || 0
    if (m < n) lost.push(n - m > 1 ? `${key} (${n - m}×)` : key)
  }
  if (a.text !== b.text) lost.push('some text')
  return lost
}
