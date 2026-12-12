import { ChevronRight, Search, X } from 'lucide-react'
import { useId, type ReactNode } from 'react'
import { Link } from 'react-router'
import type { VolcanoLevel, VolcanoSummary } from '../../../api/types'
import { LevelBlock } from '../../../components/LevelBadge'
import { LEVEL_STYLE, ROMAWI } from '../../../lib/levels'
import { formatTanggal } from '../../../lib/time'
import { countByLevel, groupByLevel, matchVolcano } from './grouping'

type Props = {
  volcanoes: VolcanoSummary[]
  query: string
  onQuery: (q: string) => void
  level: VolcanoLevel | null
  onLevel: (l: VolcanoLevel | null) => void
  /** Peta di HP disisipkan di antara filter dan daftar. */
  mapSlot?: ReactNode
}

export function VolcanoList({ volcanoes, query, onQuery, level, onLevel, mapSlot }: Props) {
  const searchId = useId()
  const counts = countByLevel(volcanoes)
  const levels = ([4, 3, 2, 1] as const).filter((l) => counts[l] > 0)
  const shown = volcanoes.filter((v) => (level === null || v.level === level) && matchVolcano(v, query))
  const groups = groupByLevel(shown)

  return (
    <div>
      <div className="space-y-3">
        <label htmlFor={searchId} className="sr-only">
          Cari gunung api
        </label>
        <div className="relative">
          <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-batu" aria-hidden="true" />
          <input
            id={searchId}
            type="search"
            value={query}
            onChange={(e) => onQuery(e.target.value)}
            placeholder="Cari nama gunung atau provinsi"
            maxLength={60}
            autoComplete="off"
            className="block w-full rounded-kontrol border border-garis-kuat bg-kertas py-2.5 pr-9 pl-9 text-[15px] outline-none placeholder:text-batu/80 focus:border-nila focus:ring-2 focus:ring-nila/25 [&::-webkit-search-cancel-button]:hidden"
          />
          {query && (
            <button
              type="button"
              onClick={() => onQuery('')}
              className="absolute top-1/2 right-1.5 grid size-8 -translate-y-1/2 place-items-center rounded-kecil text-batu hover:bg-abu hover:text-basal"
            >
              <X className="size-4" aria-hidden="true" />
              <span className="sr-only">Hapus pencarian</span>
            </button>
          )}
        </div>

        <div role="group" aria-label="Saring menurut level" className="flex flex-wrap gap-1.5">
          <FilterButton pressed={level === null} onClick={() => onLevel(null)}>
            Semua <span className="tabular text-batu">{volcanoes.length}</span>
          </FilterButton>
          {levels.map((l) => (
            <FilterButton key={l} pressed={level === l} onClick={() => onLevel(level === l ? null : l)}>
              <span
                aria-hidden="true"
                className={`inline-grid h-5 min-w-7 place-items-center rounded-[3px] px-1 text-[11px] font-extrabold ${LEVEL_STYLE[l].fill}`}
              >
                {ROMAWI[l]}
              </span>
              <span className="sr-only">Level {ROMAWI[l]}</span>
              <span className="tabular">{counts[l]}</span>
            </FilterButton>
          ))}
        </div>
      </div>

      {mapSlot}

      {groups.length === 0 ? (
        <div className="mt-8 rounded-panel border border-dashed border-garis-kuat px-4 py-6 text-center">
          <p className="text-[15px]">
            {query ? (
              <>
                Tidak ada gunung yang cocok dengan <strong className="font-semibold">“{query}”</strong>
                {level !== null && <> di Level {ROMAWI[level]}</>}.
              </>
            ) : (
              <>Tidak ada gunung di Level {level !== null ? ROMAWI[level] : ''} saat ini.</>
            )}
          </p>
          <button
            type="button"
            onClick={() => {
              onQuery('')
              onLevel(null)
            }}
            className="mt-3 rounded-kontrol px-3 py-1.5 text-sm font-semibold text-nila hover:bg-nila-muda"
          >
            Tampilkan semua gunung
          </button>
        </div>
      ) : (
        <div className="mt-6 space-y-7">
          {groups.map((g) => (
            <LevelSection key={`${g.level}-${g.levelText}`} level={g.level} levelText={g.levelText} items={g.items} />
          ))}
        </div>
      )}
    </div>
  )
}

function FilterButton({ pressed, onClick, children }: { pressed: boolean; onClick: () => void; children: ReactNode }) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      onClick={onClick}
      className={`inline-flex h-8 items-center gap-1.5 rounded-full border px-2.5 text-[13.5px] font-semibold transition-colors duration-150 ${
        pressed ? 'border-basal bg-basal text-kertas [&_.text-batu]:text-kertas/70' : 'border-garis-kuat bg-kertas text-basal hover:border-batu'
      }`}
    >
      {children}
    </button>
  )
}

function LevelSection({ level, levelText, items }: { level: VolcanoLevel; levelText: string; items: VolcanoSummary[] }) {
  const headingId = useId()
  return (
    <section aria-labelledby={headingId}>
      <div className="flex items-center gap-3">
        <LevelBlock level={level} size="sm" />
        <div className="flex min-w-0 flex-1 items-baseline justify-between gap-3 border-b border-garis pb-2">
          <h2 id={headingId} className="text-[17px] font-bold tracking-[-0.01em]">
            {levelText}
          </h2>
          <span className="tabular shrink-0 text-[13px] text-batu">{items.length} gunung</span>
        </div>
      </div>
      <ul className="mt-1 pl-14">
        {items.map((v) => (
          <li key={v.code}>
            <Link
              to={`/gunung/${v.code}`}
              aria-label={`${v.name}, ${v.level_text}, berlaku sejak ${formatTanggal(v.status_since)}`}
              className="group -mx-2 flex items-center gap-3 rounded-kontrol px-2 py-2.5 transition-colors duration-150 hover:bg-kertas"
            >
              <span className="min-w-0 flex-1">
                <span className="block truncate text-[15.5px] font-semibold">{v.name}</span>
                {v.province && <span className="block truncate text-[13px] text-batu">{v.province}</span>}
              </span>
              <span className="tabular shrink-0 text-right text-[12.5px] leading-tight text-batu">
                sejak
                <br />
                {formatTanggal(v.status_since)}
              </span>
              <ChevronRight className="size-4 shrink-0 text-garis-kuat transition-colors group-hover:text-basal" aria-hidden="true" />
            </Link>
          </li>
        ))}
      </ul>
    </section>
  )
}
