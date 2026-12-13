import { ChevronRight, Mountain, Search, X } from 'lucide-react'
import { useId, type Ref } from 'react'
import { Link } from 'react-router'
import type { VolcanoLevel, VolcanoSummary } from '../../../api/types'
import { LevelBlock } from '../../../components/LevelBadge'
import { LEVEL_NAME, ROMAWI } from '../../../lib/levels'
import { formatTanggal } from '../../../lib/time'
import { groupByLevel, matchVolcano } from './grouping'

type Props = {
  volcanoes: VolcanoSummary[]
  query: string
  onQuery: (q: string) => void
  level: VolcanoLevel | null
  onLevel: (l: VolcanoLevel | null) => void
  onReset: () => void
  searchRef?: Ref<HTMLInputElement>
}

/** Semua gunung, dikelompokkan per level. Saring level dilakukan lewat papan status di atasnya. */
export function VolcanoList({ volcanoes, query, onQuery, level, onLevel, onReset, searchRef }: Props) {
  const searchId = useId()
  const shown = volcanoes.filter((v) => (level === null || v.level === level) && matchVolcano(v, query))
  const groups = groupByLevel(shown)

  return (
    <section aria-labelledby="judul-semua">
      <div className="flex items-baseline justify-between gap-3">
        <h2 id="judul-semua" className="text-[clamp(1.25rem,2.8vw,1.65rem)] font-extrabold tracking-[-0.035em]">
          Semua gunung
        </h2>
        {level !== null && (
          <button
            type="button"
            onClick={() => onLevel(null)}
            className="inline-flex items-center gap-1 rounded-kontrol px-2 py-1 text-[13px] font-semibold text-nila hover:bg-nila-muda"
          >
            Level {ROMAWI[level]} ({LEVEL_NAME[level]}) saja
            <X className="size-3.5" aria-hidden="true" />
            <span className="sr-only">, hapus saringan</span>
          </button>
        )}
      </div>
      <div className="mt-3">
        <label htmlFor={searchId} className="sr-only">
          Cari gunung api
        </label>
        <div className="relative">
          <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-batu" aria-hidden="true" />
          <input
            id={searchId}
            ref={searchRef}
            type="search"
            value={query}
            onChange={(e) => onQuery(e.target.value)}
            placeholder="Cari nama gunung atau provinsi"
            maxLength={60}
            autoComplete="off"
            className="block w-full scroll-mt-24 rounded-kontrol border border-garis-kuat bg-kertas py-2.5 pr-9 pl-9 text-base outline-none placeholder:text-batu/80 focus:border-nila focus:ring-2 focus:ring-nila/25 [&::-webkit-search-cancel-button]:hidden"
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
      </div>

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
            onClick={onReset}
            className="mt-3 rounded-kontrol px-3 py-1.5 text-sm font-semibold text-nila hover:bg-nila-muda"
          >
            Tampilkan semua gunung
          </button>
        </div>
      ) : (
        <div className="mt-5 grid items-start gap-4 lg:grid-cols-2">
          {groups.map((g) => (
            <LevelSection key={`${g.level}-${g.levelText}`} level={g.level} levelText={g.levelText} items={g.items} />
          ))}
        </div>
      )}
    </section>
  )
}

function LevelSection({ level, levelText, items }: { level: VolcanoLevel | null; levelText: string; items: VolcanoSummary[] }) {
  const headingId = useId()
  return (
    <section aria-labelledby={headingId} className="min-w-0 rounded-panel border border-garis bg-kertas px-3 py-3 sm:px-4">
      <div className="flex items-center gap-3">
        {level ? <LevelBlock level={level} size="sm" /> : <Mountain className="size-7 shrink-0 text-batu" aria-hidden="true" />}
        <div className="flex min-w-0 flex-1 items-baseline justify-between gap-3 border-b border-garis pb-2">
          <h3 id={headingId} className="text-[17px] font-bold tracking-[-0.01em]">
            {levelText}
          </h3>
          <span className="tabular shrink-0 text-[13px] text-batu">{items.length} gunung</span>
        </div>
      </div>
      <ul className="mt-1 divide-y divide-garis/60">
        {items.map((v) => (
          <li key={v.code}>
            <Link
              to={`/gunung/${v.code}`}
              aria-label={`${v.name}, ${v.level_text}${v.status_since ? `, berlaku sejak ${formatTanggal(v.status_since)}` : ''}`}
              className="group -mx-1 flex min-h-12 items-center gap-3 rounded-kontrol px-1 py-2 hover:bg-abu"
            >
              <span className="min-w-0 flex-1">
                <span className="block truncate text-[15.5px] font-semibold">{v.name}</span>
                {v.province && <span className="block truncate text-[13px] text-batu">{v.province}</span>}
              </span>
              {v.status_since && <span className="tabular shrink-0 text-right text-[11px] font-medium text-batu">{formatTanggal(v.status_since)}</span>}
              <ChevronRight className="size-4 shrink-0 text-garis-kuat transition-colors group-hover:text-basal" aria-hidden="true" />
            </Link>
          </li>
        ))}
      </ul>
    </section>
  )
}
