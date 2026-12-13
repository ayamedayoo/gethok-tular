import { X, ZoomIn } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import {
  namaBulan,
  previousMonth,
  qualifiedLayer,
  WMS_LAYERS,
  WMS_MIN_ZOOM,
  wmsLegendUrl,
  type WmsLayerId,
  type YearMonth,
} from '../../../lib/wms'

type Props = {
  active: WmsLayerId[]
  onToggle: (id: WmsLayerId) => void
  month: YearMonth
  /** Bulan berjalan; dibandingkan dengan `month` untuk tahu apakah sudah mundur sebulan. */
  currentMonth: YearMonth
  onMonthFallback: (m: YearMonth) => void
  zoom: number
  /** Ada tile WMS yang gagal dimuat. */
  failed: boolean
  /** Ada tile WMS yang diambil dari cache lama karena server PVMBG gagal. */
  stale?: boolean
  onClose: () => void
  /** Di HP panel tampil sebagai lembar dari bawah layar. */
  sheet: boolean
}

export function LayerPanel({
  active,
  onToggle,
  month,
  currentMonth,
  onMonthFallback,
  zoom,
  failed,
  stale = false,
  onClose,
  sheet,
}: Props) {
  const headingRef = useRef<HTMLHeadingElement>(null)
  const panelRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    headingRef.current?.focus()
    const oldOverflow = document.body.style.overflow
    if (sheet) document.body.style.overflow = 'hidden'
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault()
        onClose()
        return
      }
      if (e.key !== 'Tab' || !sheet) return
      const controls = [
        ...(panelRef.current?.querySelectorAll<HTMLElement>(
          'button:not(:disabled), input:not(:disabled), a[href]',
        ) ?? []),
      ]
      const first = controls[0],
        last = controls.at(-1)
      if (
        e.shiftKey &&
        (document.activeElement === first ||
          document.activeElement === headingRef.current)
      ) {
        e.preventDefault()
        last?.focus()
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault()
        first?.focus()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => {
      window.removeEventListener('keydown', onKey)
      if (sheet) document.body.style.overflow = oldOverflow
    }
  }, [onClose, sheet])

  const tooFar = zoom < WMS_MIN_ZOOM
  const fellBack =
    month.year !== currentMonth.year || month.month !== currentMonth.month

  const panel = (
    <div
      ref={panelRef}
      role="dialog"
      aria-modal={sheet || undefined}
      aria-labelledby="judul-lapisan"
      className={
        sheet
          ? 'fixed inset-x-0 bottom-0 z-50 max-h-[78dvh] overflow-y-auto rounded-t-[16px] bg-kertas px-4 pt-3 pb-[calc(16px+env(safe-area-inset-bottom))] shadow-apung'
          : 'absolute top-3 right-3 z-10 max-h-[calc(100%-24px)] w-[320px] overflow-y-auto rounded-panel bg-kertas p-4 shadow-apung'
      }
    >
      {sheet && (
        <div
          aria-hidden="true"
          className="mx-auto mb-3 h-1 w-10 rounded-full bg-garis-kuat"
        />
      )}
      <div className="flex items-start justify-between gap-3">
        <h2
          id="judul-lapisan"
          ref={headingRef}
          tabIndex={-1}
          className="text-[15px] font-bold outline-none"
        >
          Lapisan peta resmi
        </h2>
        <button
          type="button"
          onClick={onClose}
          className="-mt-1 -mr-1 grid size-11 place-items-center rounded-kecil text-batu hover:bg-abu hover:text-basal"
        >
          <X className="size-4" aria-hidden="true" />
          <span className="sr-only">Tutup panel lapisan</span>
        </button>
      </div>

      {tooFar && (
        <p className="mt-2 flex items-start gap-2 rounded-kontrol bg-abu px-3 py-2 text-[13px] leading-snug text-batu">
          <ZoomIn className="mt-px size-4 shrink-0" aria-hidden="true" />
          Lapisan tampil saat peta diperbesar sampai skala kabupaten. Pilih
          gunung atau perbesar peta.
        </p>
      )}

      {stale && (
        <p
          role="status"
          className="mt-2 rounded-kontrol bg-basi-muda px-3 py-2 text-[13px] leading-snug text-basi"
        >
          Sebagian lapisan zona diambil dari simpanan lama karena server PVMBG
          belum menjawab, jadi mungkin tidak terbaru. Ikuti rekomendasi di laporan
          terakhir gunung.
        </p>
      )}

      {failed && (
        <p
          role="status"
          className="mt-2 rounded-kontrol bg-basi-muda px-3 py-2 text-[13px] leading-snug text-basi"
        >
          Sebagian gambar lapisan belum bisa dimuat dari server PVMBG. Peta
          dasar dan zona tetap bisa dipakai.
        </p>
      )}

      <ul className="mt-3 divide-y divide-garis">
        {WMS_LAYERS.map((def) => {
          const on = active.includes(def.id)
          const layer = qualifiedLayer(def.id, month)
          const inputId = `lapisan-${def.id}`
          return (
            <li key={def.id} className="py-2.5">
              <label
                htmlFor={inputId}
                className="flex min-h-11 cursor-pointer items-center gap-3"
              >
                <input
                  id={inputId}
                  type="checkbox"
                  checked={on}
                  onChange={() => onToggle(def.id)}
                  className="mt-0.5 size-[18px] shrink-0 accent-nila"
                />
                <span className="text-[14px] leading-snug">
                  <span className="font-semibold">{def.title}</span>
                  {def.id === 'prakiraan' && (
                    <span className="block text-[12.5px] text-batu">
                      {namaBulan(month)}
                      {fellBack && ', bulan ini belum terbit'}
                    </span>
                  )}
                </span>
              </label>
              {on && (
                <Legend
                  key={layer}
                  layer={layer}
                  title={def.title}
                  onError={
                    def.id === 'prakiraan' && !fellBack
                      ? () => onMonthFallback(previousMonth(currentMonth))
                      : undefined
                  }
                />
              )}
            </li>
          )
        })}
      </ul>

      <p className="mt-2 border-t border-garis pt-3 text-[12.5px] leading-snug text-batu">
        Sumber lapisan: MAGMA Indonesia, PVMBG. Gambar peta dimuat dari server
        PVMBG hanya untuk area yang sedang dilihat.
      </p>
    </div>
  )

  if (!sheet) return panel
  return createPortal(
    <>
      <div
        aria-hidden="true"
        className="fixed inset-0 z-50 bg-basal/35"
        onClick={onClose}
      />
      {panel}
    </>,
    document.body,
  )
}

function Legend({
  layer,
  title,
  onError,
}: {
  layer: string
  title: string
  onError?: () => void
}) {
  const [failed, setFailed] = useState(false)
  if (failed)
    return (
      <p className="mt-1.5 pl-[30px] text-[12.5px] text-batu">
        Legenda belum bisa dimuat.
      </p>
    )
  return (
    <img
      src={wmsLegendUrl(layer)}
      alt={`Legenda ${title}`}
      loading="lazy"
      className="mt-2 ml-[30px] max-w-[calc(100%-30px)]"
      onError={() => (onError ? onError() : setFailed(true))}
    />
  )
}
