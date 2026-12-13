import { ChevronRight, Search, X } from 'lucide-react'
import { useId, useState } from 'react'
import { Link } from 'react-router'
import type { VolcanoLevel, VolcanoSummary } from '../../../api/types'
import { FotoGunung } from '../../../components/FotoGunung'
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
}

/** Semua gunung, dikelompokkan per level. Saring level dilakukan lewat papan status di atasnya. */
export function VolcanoList({
  volcanoes,
  query,
  onQuery,
  level,
  onLevel,
}: Props) {
  const searchId = useId()
  const [expanded, setExpanded] = useState(false)
  const shown = volcanoes.filter(
    (v) => (level === null || v.level === level) && matchVolcano(v, query),
  )
  const limited = !expanded && !query && level === null && shown.length > 6
  const groups = groupByLevel(
    limited ? [...shown].sort((a, b) => b.level - a.level).slice(0, 6) : shown,
  )

  return (
    <section aria-labelledby="judul-semua">
      <div className="flex items-baseline justify-between gap-3">
        <h2
          id="judul-semua"
          className="text-[17px] font-bold tracking-[-0.01em]"
        >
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
          <Search
            className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-batu"
            aria-hidden="true"
          />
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
      </div>

      {groups.length === 0 ? (
        <div className="mt-8 rounded-panel border border-dashed border-garis-kuat px-4 py-6 text-center">
          <p className="text-[15px]">
            {query ? (
              <>
                Tidak ada gunung yang cocok dengan{' '}
                <strong className="font-semibold">“{query}”</strong>
                {level !== null && <> di Level {ROMAWI[level]}</>}.
              </>
            ) : (
              <>
                Tidak ada gunung di Level {level !== null ? ROMAWI[level] : ''}{' '}
                saat ini.
              </>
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
        <div className="mt-5 space-y-7">
          {groups.map((g) => (
            <LevelSection
              key={`${g.level}-${g.levelText}`}
              level={g.level}
              levelText={g.levelText}
              items={g.items}
            />
          ))}
        </div>
      )}
      {limited && (
        <button
          className="btn-secondary mt-5 w-full"
          onClick={() => setExpanded(true)}
        >
          Lihat semua {shown.length} gunung
        </button>
      )}
    </section>
  )
}

function LevelSection({
  level,
  levelText,
  items,
}: {
  level: VolcanoLevel | 0
  levelText: string
  items: VolcanoSummary[]
}) {
  const headingId = useId()
  return (
    <section aria-labelledby={headingId}>
      <div className="flex items-center gap-3">
        <LevelBlock level={level} size="sm" />
        <div className="flex min-w-0 flex-1 items-baseline justify-between gap-3 border-b border-garis pb-2">
          <h3
            id={headingId}
            className="text-[17px] font-bold tracking-[-0.01em]"
          >
            {levelText}
          </h3>
          <span className="tabular shrink-0 text-[13px] text-batu">
            {items.length} gunung
          </span>
        </div>
      </div>
      <ul className="mt-1 sm:pl-14">
        {items.map((v) => (
          <li key={v.code}>
            <Link
              to={`/gunung/${v.code}`}
              aria-label={`${v.name}, ${v.level_text}, laporan terakhir ${formatTanggal(v.status_since)}`}
              className="volcano-row lift group -mx-2 flex items-center gap-3 rounded-kontrol px-2 py-2.5 transition-colors duration-150 hover:bg-kertas"
            >
              <FotoGunung
                code={v.code}
                name={v.name}
                ukuran="kecil"
                className="size-12 shrink-0 rounded-xl sm:size-14"
              />
              <span className="min-w-0 flex-1">
                <span className="block truncate text-[15.5px] font-semibold">
                  {v.name}
                </span>
                {v.province && (
                  <span className="block truncate text-[13px] text-batu">
                    {v.province}
                  </span>
                )}
              </span>
              <span className="tabular shrink-0 text-right text-[12.5px] leading-tight text-batu">
                laporan
                <br />
                {formatTanggal(v.status_since)}
              </span>
              <ChevronRight
                className="size-4 shrink-0 text-garis-kuat transition-colors group-hover:text-basal"
                aria-hidden="true"
              />
            </Link>
          </li>
        ))}
      </ul>
    </section>
  )
}
