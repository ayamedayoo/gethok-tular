import type { VolcanoLevel, VolcanoSummary } from '../../../api/types'
import { LEVEL_NAME, LEVEL_STYLE, ROMAWI } from '../../../lib/levels'
import { formatHari, formatJam } from '../../../lib/time'
import { countByLevel } from './grouping'

type Props = {
  volcanoes: VolcanoSummary[]
  updatedAt: string | null
  level: VolcanoLevel | null
  onLevel: (l: VolcanoLevel | null) => void
  className?: string
}

/**
 * Papan status nasional: empat papan level seperti rambu, jumlah gunung di tiap level,
 * sekaligus tombol saring daftar. Jumlah dihitung dari daftar resmi, bukan perkiraan.
 */
export function StatusBoard({ volcanoes, updatedAt, level, onLevel, className = '' }: Props) {
  const counts = countByLevel(volcanoes)

  return (
    <section aria-labelledby="judul-status" className={`relative isolate overflow-hidden bg-basal text-kertas ${className}`}>
      <Contours />
      <p className="text-[13px] text-kertas/70">{formatHari()}</p>
      <h1 id="judul-status" className="mt-1 text-[28px] leading-tight font-bold tracking-[-0.02em]">
        Status gunung api
      </h1>
      <p className="mt-1 text-[14px] leading-relaxed text-kertas/75">
        {volcanoes.length} gunung dari MAGMA Indonesia, PVMBG
        {updatedAt && (
          <>
            , diperbarui pukul <span className="tabular">{formatJam(updatedAt)}</span>
          </>
        )}
        .
      </p>

      <div role="group" aria-label="Saring daftar menurut level" className="mt-5 grid grid-cols-4 gap-2">
        {([4, 3, 2, 1] as const).map((l) => {
          const n = counts[l]
          const pressed = level === l
          return (
            <button
              key={l}
              type="button"
              disabled={n === 0}
              aria-pressed={pressed}
              aria-label={`Level ${ROMAWI[l]} ${LEVEL_NAME[l]}: ${n} gunung`}
              onClick={() => onLevel(pressed ? null : l)}
              className={`group overflow-hidden rounded-kontrol text-center transition-[box-shadow,opacity] duration-150 disabled:cursor-default disabled:opacity-35 ${
                pressed
                  ? 'shadow-[0_0_0_2px_var(--color-basal),0_0_0_4px_var(--color-kertas)]'
                  : 'shadow-[0_0_0_1px_rgb(255_255_255/0.14)] enabled:hover:shadow-[0_0_0_1px_rgb(255_255_255/0.45)]'
              }`}
            >
              <span
                aria-hidden="true"
                className={`flex h-11 items-center justify-center text-[21px] font-extrabold tracking-[-0.02em] ${LEVEL_STYLE[l].fill}`}
              >
                {ROMAWI[l]}
              </span>
              <span aria-hidden="true" className="block bg-kertas/[0.07] px-1 pt-2 pb-2">
                <span className="tabular block text-[24px] leading-none font-bold">{n}</span>
                <span className="mt-1 block text-[12px] text-kertas/70">{LEVEL_NAME[l]}</span>
              </span>
            </button>
          )
        })}
      </div>
    </section>
  )
}

/** Garis kontur kerucut gunung, samar, sebagai latar papan. */
function Contours() {
  const rings = [26, 46, 68, 92, 118, 146, 176, 208]
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 420 300"
      preserveAspectRatio="xMaxYMin slice"
      className="pointer-events-none absolute inset-0 -z-10 h-full w-full"
    >
      <g fill="none" stroke="#ffffff" strokeOpacity="0.075" strokeWidth="1.2">
        {rings.map((r, i) => (
          <ellipse
            key={r}
            cx={352 - i * 2.5}
            cy={40 + i * 1.8}
            rx={r * 1.18}
            ry={r * 0.86}
            transform={`rotate(${-14 + i * 2.2} 352 40)`}
          />
        ))}
      </g>
    </svg>
  )
}
