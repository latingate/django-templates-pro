// Contract check between the editor and the Python compiler.
//
// 1. Parses every sample template/block through the real TipTap schema
//    (src/schema.js, the one the browser uses) and serialises it back with
//    getHTML(), exactly like the browser does (including html.js's handling of
//    text without a <p>).
// 2. Writes the results to tests/fixtures/editor_roundtrip/*.html.
// tests/test_contract.py then compiles each file and asserts the output is
// identical to compiling the original sample.
// 3. Does the same for the email signatures of tests/fixtures/signatures/
//    (output: editor_roundtrip/signatures--*.html); test_contract.py checks that
//    they come back unchanged.
//
//   npm run contract
import { readFileSync, writeFileSync, readdirSync, mkdirSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { Window } from 'happy-dom'

const win = new Window()
for (const k of ['window', 'document', 'navigator', 'Node', 'HTMLElement', 'DOMParser', 'Element', 'getComputedStyle', 'MutationObserver']) {
  Object.defineProperty(globalThis, k, { value: k === 'window' ? win : win[k], configurable: true, writable: true })
}

const { Editor } = await import('@tiptap/core')
const { schemaExtensions } = await import('../src/schema.js')
const { toEditor, fromEditor } = await import('../src/html.js')

const here = dirname(fileURLToPath(import.meta.url))
const samples = join(here, '../../example/demo/samples')
const signatures = join(here, '../../tests/fixtures/signatures')
const out = join(here, '../../tests/fixtures/editor_roundtrip')
mkdirSync(out, { recursive: true })

export function roundtrip(src) {
  const editor = new Editor({ extensions: schemaExtensions(), content: toEditor(src), element: document.createElement('div') })
  const html = fromEditor(editor.getHTML())
  editor.destroy()
  return html
}

const sources = [
  ...['templates', 'blocks', 'gallery'].map((kind) => [kind, join(samples, kind)]),
  ['signatures', signatures],
]
let n = 0
for (const [kind, dir] of sources) {
  for (const file of readdirSync(dir).filter((f) => f.endsWith('.html'))) {
    writeFileSync(join(out, `${kind}--${file}`), roundtrip(readFileSync(join(dir, file), 'utf8')))
    n++
  }
}
console.log(`wrote ${n} round-tripped samples to tests/fixtures/editor_roundtrip/`)
