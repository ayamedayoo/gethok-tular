import { useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { API_MODE } from '../api/config'

/**
 * Tampil hanya saat VITE_API_MODE=mock. Mencegah data contoh terbaca sebagai data MAGMA,
 * termasuk di screenshot dan rekaman.
 */
export function MockBanner() {
  const qc = useQueryClient()
  const [stale, setStale] = useState(false)

  if (API_MODE !== 'mock') return null

  async function toggleStale() {
    const { update, getState } = await import('../api/mock/store')
    update((s) => ({ ...s, staleTest: !s.staleTest }))
    setStale(getState().staleTest)
    await qc.invalidateQueries()
  }

  async function reset() {
    const { resetMock } = await import('../api/mock/store')
    resetMock()
    setStale(false)
    await qc.invalidateQueries()
  }

  return (
    <div className="border-b border-dashed border-nila/35 bg-nila-muda text-[13px] text-nila-tua">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-4 gap-y-1 px-4 py-1.5">
        <p>
          <strong className="font-semibold">Data contoh</strong> · latihan
        </p>
        <details className="relative ml-auto">
          <summary className="flex min-h-11 cursor-pointer items-center py-1 text-xs">
            Pengaturan latihan
          </summary>
          <div className="absolute right-0 top-full z-[70] grid min-w-44 gap-3 rounded-xl border border-garis bg-white p-4 shadow-apung">
            <button
              type="button"
              onClick={toggleStale}
              className="min-h-11 text-left text-xs"
            >
              {stale ? 'Kembalikan data segar' : 'Uji data kedaluwarsa'}
            </button>
            <button
              type="button"
              onClick={reset}
              className="min-h-11 text-left text-xs"
            >
              Atur ulang
            </button>
          </div>
        </details>
      </div>
    </div>
  )
}
