/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import { offlineShell } from './pwa'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss(), offlineShell()],
  server: { port: 5173 },
  build: {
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
