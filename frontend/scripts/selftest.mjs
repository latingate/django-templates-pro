// Self-test of the editor's HTML handling (src/html.js, the source mode's toolbar), run
// with the real TipTap schema under happy-dom:   npm test
import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { Window } from 'happy-dom'

const win = new Window()
for (const k of ['window', 'document', 'navigator', 'Node', 'HTMLElement', 'DOMParser', 'Element', 'getComputedStyle', 'MutationObserver']) {
  Object.defineProperty(globalThis, k, { value: k === 'window' ? win : win[k], configurable: true, writable: true })
}

const { Editor } = await import('@tiptap/core')
const { schemaExtensions } = await import('../src/schema.js')
const { toEditor, fromEditor, prettyHTML, lostParts } = await import('../src/html.js')
const { toolbarItems, PRESETS } = await import('../src/editor.js')

const here = dirname(fileURLToPath(import.meta.url))
const signatures = join(here, '../../tests/fixtures/signatures')

const roundtrip = (src) => {
  const editor = new Editor({ extensions: schemaExtensions(), content: toEditor(src), element: document.createElement('div') })
  const html = fromEditor(editor.getHTML())
  editor.destroy()
  return html
}

let n = 0
const test = (name, fn) => {
  try {
    fn()
    n++
  } catch (e) {
    console.error(`FAIL ${name}`)
    throw e
  }
}

for (const file of readdirSync(signatures).filter((f) => f.endsWith('.html'))) {
  const src = readFileSync(join(signatures, file), 'utf8')
  test(`${file}: nothing is lost`, () => assert.deepEqual(lostParts(src, roundtrip(src)), []))
  test(`${file}: the source view shows the same document`, () => {
    const once = roundtrip(src)
    assert.equal(roundtrip(prettyHTML(once)), once)
    assert.equal(prettyHTML(roundtrip(prettyHTML(once))), prettyHTML(once))
  })
}

test('text without a block keeps having none', () => {
  assert.equal(roundtrip('Name<br>Title'), 'Name<br>Title')
  assert.equal(roundtrip('<table><tbody><tr><td>a <b>b</b></td></tr></tbody></table>'),
    '<table><tbody><tr><td>a <strong>b</strong></td></tr></tbody></table>')
  assert.equal(roundtrip('<div>x<p>y</p>z</div>'), '<div>x<p>y</p>z</div>')
})

test('ordinary editor HTML is not touched', () => {
  const html = '<p style="text-align: center;">Hi <span data-tp="var" data-path="a.b">B</span></p>'
  assert.equal(fromEditor(html), html)
  assert.equal(toEditor('<p>x</p><table><tbody><tr><td><p>y</p></td></tr></tbody></table>'),
    '<p>x</p><table><tbody><tr><td><p>y</p></td></tr></tbody></table>')
})

test('the empty paragraph TipTap keeps after a final table is not saved', () => {
  assert.equal(fromEditor('<table><tbody><tr><td>x</td></tr></tbody></table><p></p>'), '<table><tbody><tr><td>x</td></tr></tbody></table>')
  assert.equal(fromEditor('<p>a</p><p></p>'), '<p>a</p><p></p>')
})

test('toolbar colours are written as #rrggbb', () => {
  assert.equal(fromEditor('<p><span style="color: rgb(11, 83, 148);">x</span></p>'), '<p><span style="color: #0b5394">x</span></p>')
})

test('styles keep what was written (CSS object model rewrites them)', () => {
  const out = fromEditor('<td style="margin: 0px; color: rgb(1, 2, 3);" data-tp-style="margin: 0; mso-line-height-rule: exactly">x</td>'.replace(/td/g, 'div'))
  assert.equal(out, '<div style="color: #010203; margin: 0; mso-line-height-rule: exactly">x</div>')
})

test('what the editor drops is reported', () => {
  const lost = lostParts('<p class="a" onclick="x()"><font color="red">x</font></p><script>1</script><table><caption>c</caption><tbody><tr><td>y</td></tr></tbody></table>',
    roundtrip('<p class="a" onclick="x()"><font color="red">x</font></p><script>1</script><table><caption>c</caption><tbody><tr><td>y</td></tr></tbody></table>'))
  for (const want of ['class on <p>', 'onclick on <p>', '<font>', 'color on <font>', '<script>', '<caption>', 'some text']) {
    assert.ok(lost.includes(want), `${want} not in ${JSON.stringify(lost)}`)
  }
})

test('what the editor only rewrites is not reported', () => {
  const src = '<p><b>a</b> <i>b</i> <strike>c</strike></p><table><thead><tr><th>h</th></tr></thead><tbody><tr><td>d</td></tr></tbody></table>'
  assert.deepEqual(lostParts(src, roundtrip(src)), [])
})

test('pretty-printing only adds space between blocks', () => {
  const html = '<table><tbody><tr><td><p>a <b>b</b></p><p>c</p></td><td>x <i>y</i></td></tr></tbody></table><p>z</p>'
  assert.equal(prettyHTML(html), [
    '<table>', '  <tbody>', '    <tr>', '      <td>', '        <p>a <b>b</b></p>', '        <p>c</p>', '      </td>',
    '      <td>x <i>y</i></td>', '    </tr>', '  </tbody>', '</table>', '<p>z</p>',
  ].join('\n'))
})

test('the source item follows config.source', () => {
  assert.ok(toolbarItems(PRESETS.full, true).includes('source'))
  assert.ok(!toolbarItems(PRESETS.full, false).includes('source'))
  const simple = toolbarItems(PRESETS.simple, true)
  assert.equal(simple[simple.indexOf('preview') - 1], 'source')
  assert.deepEqual(toolbarItems(['bold'], true), ['bold', '>', 'source'])
  assert.deepEqual(toolbarItems(['source', 'bold'], false), ['bold'])
})

console.log(`${n} checks passed`)
