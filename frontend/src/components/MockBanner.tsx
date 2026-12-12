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
          <strong className="font-semibold">Mode data contoh.</strong> Status, angka, dan teks di layar ini bukan data MAGMA.
        </p>
        <div className="ml-auto flex gap-3">
          <button type="button" onClick={toggleStale} className="underline decoration-nila/40 underline-offset-2 hover:decoration-nila">
            {stale ? 'Kembalikan data segar' : 'Uji data kedaluwarsa'}
          </button>
          <button type="button" onClick={reset} className="underline decoration-nila/40 underline-offset-2 hover:decoration-nila">
            Atur ulang
          </button>
        </div>
      </div>
    </div>
  )
}
