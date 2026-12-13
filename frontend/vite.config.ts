/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import { offlineShell } from './pwa'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { readFileSync } from 'node:fs'

// Pengujian gabungan memakai origin yang sama dan kebijakan CSP deployment.
const uiProxy = process.env.UI_API_PROXY
const productionCsp = uiProxy ? readFileSync(new URL('../infra/Caddyfile', import.meta.url), 'utf8')
  .match(/header Content-Security-Policy "([^"]+)"/)?.[1] : undefined

export default defineConfig({
  plugins: [react(), tailwindcss(), offlineShell()],
  server: { port: 5173 },
  preview: uiProxy ? {
    proxy: { '/api': { target: uiProxy } },
    headers: productionCsp ? { 'Content-Security-Policy': productionCsp } : undefined,
  } : undefined,
  build: {
    license: { fileName: 'third-party-licenses.md' },
    // Satu-satunya chunk di atas 500 kB adalah MapLibre, dan itu disengaja.
    chunkSizeWarningLimit: 1100,
    rollupOptions: {
      output: {
        // MapLibre besar (±285 kB gzip); dipisah supaya halaman tanpa peta tetap ringan di HP.
        manualChunks: { maplibre: ['maplibre-gl'] },
      },
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: './src/test/setup.ts',
    css: false,
  },
})
