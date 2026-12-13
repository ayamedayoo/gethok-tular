import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './styles/index.css'
import { applyAkses } from './lib/akses'
import App from './App'
import { muatUlangSekali } from './lib/muatUlang'

applyAkses()
createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)

// Rilis baru mengganti nama berkas JS; tab lama dimuat ulang sekali agar tidak gagal memuat halaman.
window.addEventListener('vite:preloadError', (event) => {
  if (muatUlangSekali()) event.preventDefault()
})

if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register(`${import.meta.env.BASE_URL}sw.js`).catch(() => {
      // Aplikasi tetap dapat dipakai jika penyimpanan offline diblokir browser.
    })
  })
}
