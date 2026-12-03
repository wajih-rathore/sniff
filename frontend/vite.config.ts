import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// `vite preview` (Docker and the public demo) serves the built launcher and passes /api to the back end, so both share
// one address. The back end only answers requests addressed to localhost, so the proxy says that is where they go.
export default defineConfig(({ mode }) => {
  const api = loadEnv(mode, '.', 'SNIFF_').SNIFF_API_TARGET ?? 'http://127.0.0.1:8000'
  return {
    plugins: [react(), tailwindcss()],
    preview: { proxy: { '/api': { target: api, headers: { host: 'localhost' }, rewrite: (p) => p.replace(/^\/api/, '') } } },
  }
})
