import type { VolcanoLevel, VolcanoSummary } from '../../../api/types'
import { NumberIcon } from '../../../components/NumberIcon'
import { LEVEL_NAME, LEVEL_STYLE, ROMAWI } from '../../../lib/levels'
import { countByLevel } from './grouping'

export function StatusBoard({ volcanoes, level, onLevel }: {
  volcanoes: VolcanoSummary[]
  level: VolcanoLevel | null
  onLevel: (level: VolcanoLevel | null) => void
}) {
  const counts = countByLevel(volcanoes)

  return (
    <div role="group" aria-label="Saring gunung menurut level" className="grid grid-cols-4 gap-1.5 sm:gap-2.5">
      {([4, 3, 2, 1] as const).map((value) => {
        const count = counts[value]
        const selected = level === value
        return (
          <button
            key={value}
            type="button"
            disabled={count === 0 && !selected}
            aria-pressed={selected}
            aria-label={`Level ${ROMAWI[value]} ${LEVEL_NAME[value]}: ${count} gunung`}
            onClick={() => onLevel(selected ? null : value)}
            style={{ borderTopColor: LEVEL_STYLE[value].hex }}
            className={`grid min-h-[76px] min-w-0 content-start gap-1 rounded-panel border border-t-[3px] px-2 py-2 text-left sm:min-h-[104px] sm:gap-2 sm:px-3.5 sm:py-3 ${
              selected ? `${LEVEL_STYLE[value].ring} ${LEVEL_STYLE[value].soft}` : 'border-garis bg-kertas enabled:hover:border-nila'
            }`}
          >
            <span className="flex items-center justify-between gap-0.5 sm:gap-2" aria-hidden="true">
              <span className="tabular text-[22px] leading-none font-bold tracking-[-0.055em] sm:text-[34px]">{count}</span>
              <span className={`grid size-6 shrink-0 place-items-center rounded-kecil sm:size-9 ${LEVEL_STYLE[value].soft}`}>
                <NumberIcon value={value} className="size-[20px] sm:size-[25px]" />
              </span>
            </span>
            <span className="text-[11px] leading-tight font-semibold text-basal sm:text-sm">{LEVEL_NAME[value]}</span>
          </button>
        )
      })}
    </div>
  )
}
