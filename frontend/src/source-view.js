// The code view of the editor's HTML source mode: CodeMirror 6 with HTML highlighting.
//
// Built as its own file (templates-pro-source.js, global `TemplatesProSource`, see
// vite.source.config.js) and loaded by editor.js the first time someone opens source
// mode, so the main bundle does not grow. editor.js falls back to a <textarea> when
// this file cannot be loaded.
import { EditorState } from '@codemirror/state'
import { EditorView, keymap, lineNumbers, highlightActiveLine, highlightActiveLineGutter, drawSelection } from '@codemirror/view'
import { defaultKeymap, history, historyKeymap, indentWithTab } from '@codemirror/commands'
import { syntaxHighlighting, defaultHighlightStyle, bracketMatching, indentOnInput, indentUnit, LRLanguage, LanguageSupport, indentNodeProp, foldNodeProp } from '@codemirror/language'
import { parser } from '@lezer/html'

// The HTML grammar alone (it ships its own highlighting tags). @codemirror/lang-html would
// add the CSS and JavaScript languages for <style>/<script>, which the sanitiser drops
// anyway, and triple the size of this file.
const htmlLanguage = LRLanguage.define({
  name: 'html',
  parser: parser.configure({
    props: [
      indentNodeProp.add({ Element: (cx) => cx.baseIndent + cx.unit }),
      foldNodeProp.add({ Element: (node) => {
        const first = node.firstChild
        const last = node.lastChild
        return first && last && first.to < last.from ? { from: first.to, to: last.type.name === 'CloseTag' ? last.from : node.to } : null
      } }),
    ],
  }),
  languageData: { commentTokens: { block: { open: '<!--', close: '-->' } } },
})

/**
 * Create a code view in `parent`.
 *
 * @param {HTMLElement} parent
 * @param {{ doc: string, onChange?: (value: string) => void }} options
 * @returns {{ getValue(): string, setValue(v: string): void, focus(): void, destroy(): void, dom: HTMLElement }}
 */
export function create(parent, { doc = '', onChange } = {}) {
  const view = new EditorView({
    parent,
    state: EditorState.create({
      doc,
      extensions: [
        lineNumbers(),
        highlightActiveLineGutter(),
        highlightActiveLine(),
        drawSelection(),
        history(),
        indentOnInput(),
        indentUnit.of('  '),
        bracketMatching(),
        syntaxHighlighting(defaultHighlightStyle, { fallback: true }),
        new LanguageSupport(htmlLanguage),
        keymap.of([...defaultKeymap, ...historyKeymap, indentWithTab]),
        EditorView.lineWrapping,
        // HTML source is always left to right, even in a right-to-left editor.
        EditorView.contentAttributes.of({ dir: 'ltr', spellcheck: 'false', 'aria-label': 'HTML source' }),
        EditorView.updateListener.of((u) => {
          if (u.docChanged && onChange) onChange(u.state.doc.toString())
        }),
      ],
    }),
  })
  return {
    dom: view.dom,
    getValue: () => view.state.doc.toString(),
    setValue: (v) => view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: v } }),
    focus: () => view.focus(),
    destroy: () => view.destroy(),
  }
}
