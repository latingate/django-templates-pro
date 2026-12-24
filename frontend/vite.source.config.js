import { defineConfig } from 'vite'
import { resolve } from 'node:path'

// Second bundle: the CodeMirror code view of the HTML source mode (global
// `TemplatesProSource`). The editor loads it only when source mode is first opened.
// IIFE builds cannot be split, hence a separate build; it runs after vite.config.js
// and must not empty the output folder.
export default defineConfig(({ mode }) => ({
  build: {
    outDir: resolve(__dirname, '../src/templates_pro/static/templates_pro/editor'),
    emptyOutDir: false,
    sourcemap: mode === 'development',
    minify: mode !== 'development',
    lib: {
      entry: resolve(__dirname, 'src/source-view.js'),
      name: 'TemplatesProSource',
      formats: ['iife'],
      fileName: () => 'templates-pro-source.js',
    },
  },
}))
