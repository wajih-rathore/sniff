import { resolve } from 'node:path'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// One HTML file per page, so every page has its own URL on GitHub Pages (https://wajih-rathore.github.io/sniff/).
const pages = ['index', 'install', 'guide', 'privacy', 'faq']

export default defineConfig({
  base: '/sniff/',
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': resolve(import.meta.dirname, 'src') } },
  build: { rolldownOptions: { input: Object.fromEntries(pages.map((p) => [p, resolve(import.meta.dirname, `${p}.html`)])) } },
})
