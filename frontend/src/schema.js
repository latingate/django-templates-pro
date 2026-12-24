// The editor's schema: every extension that decides which HTML the editor keeps.
// Shared by editor.js and scripts/contract.mjs (the editor ⇄ compiler contract check),
// so the check always runs the schema the browser runs.
import StarterKit from '@tiptap/starter-kit'
import TextAlign from '@tiptap/extension-text-align'
import { TextStyle, Color, FontFamily, FontSize } from '@tiptap/extension-text-style'
import Highlight from '@tiptap/extension-highlight'
import Image from '@tiptap/extension-image'

import {
  TpVariable, TpConstant, TpDynamic, TpBlock, TpRepeat, TpIf, TpTableRow, TpTextDirection,
  TpEmailAttrs, TpDiv, TpTable, TpTableCell, TpTableHeader,
} from './extensions.js'

export function schemaExtensions(ctx = null) {
  return [
    StarterKit.configure({
      heading: { levels: [1, 2, 3, 4] },
      // No default target/rel: a link keeps what was written (the link dialog sets them).
      link: { openOnClick: false, autolink: true, protocols: ['mailto', 'tel'], HTMLAttributes: { target: null, rel: null } },
    }),
    TextStyle,
    Color,
    FontFamily,
    FontSize,
    Highlight.configure({ multicolor: true }),
    TextAlign.configure({ types: ['heading', 'paragraph'] }),
    TpTextDirection,
    TpEmailAttrs,
    // Inline, so an image can sit in a line of text and inside a link (<a><img></a>).
    Image.configure({ inline: true, allowBase64: true }),
    TpTable.configure({ resizable: false }),
    TpTableRow,
    TpTableHeader,
    TpTableCell,
    TpDiv,
    TpVariable.configure({ ctx }),
    TpConstant.configure({ ctx }),
    TpDynamic.configure({ ctx }),
    TpBlock.configure({ ctx }),
    TpRepeat.configure({ ctx }),
    TpIf.configure({ ctx }),
  ]
}
