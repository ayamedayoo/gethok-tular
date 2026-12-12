import type { VolcanoLevel, VolcanoSummary } from '../../../api/types'
import { LEVEL_NAME, LEVEL_STYLE, ROMAWI } from '../../../lib/levels'
import { formatJam } from '../../../lib/time'
import { countByLevel } from './grouping'

type Props = {
  volcanoes: VolcanoSummary[]
  updatedAt: string | null
  level: VolcanoLevel | null
  onLevel: (l: VolcanoLevel | null) => void
  compact?: boolean
  className?: string
}
export function StatusBoard({
  volcanoes,
  updatedAt,
  level,
  onLevel,
  compact = false,
  className = '',
}: Props) {
  const counts = countByLevel(volcanoes)
  return (
    <section aria-labelledby="judul-status" className={className}>
      <h1
        id="judul-status"
        className={compact ? 'sr-only' : 'text-2xl font-extrabold'}
      >
        Status gunung api
      </h1>
      {!compact && (
        <p className="mt-1 text-sm text-batu">
          {volcanoes.length} gunung · diperbarui{' '}
          {updatedAt ? formatJam(updatedAt) : '—'}
        </p>
      )}
      <div
        role="group"
        aria-label="Saring daftar menurut level"
        className="grid grid-cols-4 gap-2"
      >
        {([4, 3, 2, 1] as const).map((l) => (
          <button
            key={l}
            type="button"
            disabled={counts[l] === 0}
            aria-pressed={level === l}
            aria-label={`Level ${ROMAWI[l]} ${LEVEL_NAME[l]}: ${counts[l]} gunung`}
            onClick={() => onLevel(level === l ? null : l)}
            className={`overflow-hidden rounded-2xl border bg-white py-2 text-center shadow-sm ${level === l ? 'border-basal ring-2 ring-basal' : 'border-white'} disabled:opacity-80`}
          >
            <span
              className={`mx-auto inline-block rounded-md px-2 py-0.5 text-xs font-bold ${LEVEL_STYLE[l].fill}`}
            >
              {ROMAWI[l]}
            </span>
            <span className="tabular mt-1 block text-2xl font-extrabold text-basal">
              {counts[l]}
            </span>
            <span className="block text-[11px] font-semibold text-batu">
              {LEVEL_NAME[l]}
            </span>
          </button>
        ))}
      </div>
    </section>
  )
}
