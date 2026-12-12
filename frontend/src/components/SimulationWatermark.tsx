import { FlaskConical } from 'lucide-react'
import { useSimulationActive } from '../api/simulation'

const TEXT = 'SIMULASI — BUKAN DATA RESMI'

// Pola teks diagonal berulang; dibuat sebagai SVG supaya tetap tajam di layar mana pun.
const PATTERN = `url("data:image/svg+xml,${encodeURIComponent(
  `<svg xmlns='http://www.w3.org/2000/svg' width='640' height='320'><text x='320' y='168' text-anchor='middle' transform='rotate(-24 320 160)' font-family='sans-serif' font-size='24' font-weight='800' letter-spacing='1.5' fill='#b0103f'>${TEXT}</text></svg>`,
)}")`

/**
 * Watermark wajib saat mode simulasi aktif (PRD R14, F12): merah, diagonal, di seluruh layar,
 * ditambah bingkai dan banner yang tidak bisa disangka bagian dari data resmi.
 */
export function SimulationWatermark() {
  const active = useSimulationActive()
  if (!active) return null

  return (
    <>
      <div
        role="alert"
        className="sticky top-0 z-[60] flex items-center justify-center gap-2 bg-sim px-4 py-1.5 text-center text-[13px] font-semibold text-kertas"
      >
        <FlaskConical className="size-4 shrink-0" aria-hidden="true" />
        Mode simulasi aktif. Data latihan, bukan data resmi MAGMA.
      </div>
      <div
        aria-hidden="true"
        data-testid="simulation-watermark"
        className="pointer-events-none fixed inset-0 z-[55] bg-[length:440px_220px] opacity-[0.13] sm:bg-[length:640px_320px]"
        style={{ backgroundImage: PATTERN, backgroundRepeat: 'repeat' }}
      >
        <span className="sr-only">{TEXT}</span>
      </div>
      <div aria-hidden="true" className="pointer-events-none fixed inset-0 z-[56] shadow-[inset_0_0_0_5px_var(--color-sim)]" />
    </>
  )
}
