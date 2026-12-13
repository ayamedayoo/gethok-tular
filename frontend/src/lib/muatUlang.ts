import { lazy, type ComponentType } from 'react'

/**
 * Setelah rilis baru, nama berkas JS berganti (hash isi). Tab yang masih memuat versi lama akan
 * gagal mengambil halaman yang dimuat terpisah. Muat ulang sekali agar memakai versi terbaru;
 * penanda di sessionStorage mencegah putaran muat ulang tanpa henti.
 */
const KUNCI = 'gt-muat-ulang-versi'
const JEDA_MS = 30_000

export function galatVersiLama(e: unknown) {
  const pesan = e instanceof Error ? `${e.name} ${e.message}` : String(e)
  return /dynamically imported module|Importing a module script failed|error loading dynamically imported|ChunkLoadError|Unable to preload CSS/i.test(pesan)
}

export function muatUlangSekali(): boolean {
  const terakhir = Number(sessionStorage.getItem(KUNCI) || 0)
  if (Date.now() - terakhir < JEDA_MS) return false
  sessionStorage.setItem(KUNCI, String(Date.now()))
  window.location.reload()
  return true
}

export function lazyMuat<T extends ComponentType<object>>(muat: () => Promise<{ default: T }>) {
  return lazy(() =>
    muat().catch((e: unknown) => {
      if (galatVersiLama(e) && muatUlangSekali()) return new Promise<{ default: T }>(() => {})
      throw e
    }),
  )
}
