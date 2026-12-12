import { useState } from 'react'
import { Link } from 'react-router'
import {
  Activity,
  Mountain,
  MoveDownRight,
  ArrowUpRight,
  Search,
  Clock3,
} from 'lucide-react'
import { useData } from '../../api/operations'
import type { AlertSummary } from '../../api/types'
import { DataSource, DataState, Screen } from '../../components/Workspace'
import { OperationalMap } from '../../components/map/OperationalMap'
import { formatWaktu } from '../../lib/time'

const FILTERS = [
  { id: 'all', title: 'Semua kabar', icon: Activity },
  { id: 'volcano', title: 'Gunung api', icon: Mountain },
  { id: 'earthquake', title: 'Gempa & tsunami', icon: Activity },
  { id: 'landslide', title: 'Gerakan tanah', icon: MoveDownRight },
] as const
const category = (a: AlertSummary) =>
  a.source_type === 'EQ'
    ? 'earthquake'
    : a.source_type === 'GM'
      ? 'landslide'
      : 'volcano'
const LABELS = {
  VAR: 'Aktivitas gunung api',
  VEN: 'Laporan letusan',
  VONA: 'Abu vulkanik',
  EQ: 'Gempa & tsunami',
  GM: 'Gerakan tanah',
  LAPSUS: 'Laporan khusus',
}

export default function KabarListPage() {
  const [filter, setFilter] = useState('all')
  const [search, setSearch] = useState('')
  const q = useData<AlertSummary[]>('/api/public/alerts?limit=50', true, 30000)
  const all = q.data?.data ?? []
  const shown = all.filter(
    (a) =>
      (filter === 'all' || category(a) === filter) &&
      (a.title + a.excerpt).toLowerCase().includes(search.toLowerCase()),
  )
  return (
    <Screen
      title="Kabar kebencanaan"
      subtitle="Gunung api, gempa/tsunami, dan gerakan tanah"
    >
      <div className="hazard-filters" aria-label="Jenis kebencanaan">
        {FILTERS.map(({ id, title, icon: Icon }) => (
          <button
            key={id}
            type="button"
            aria-pressed={filter === id}
            onClick={() => setFilter(id)}
          >
            <Icon className="size-5" />
            <span>{title}</span>
            <strong>
              {all.filter((a) => id === 'all' || category(a) === id).length}
            </strong>
          </button>
        ))}
      </div>
      <DataState pending={q.isPending} error={q.error}>
        <div className="news-layout">
          <section>
            <div className="news-search">
              <Search className="size-4" />
              <input
                aria-label="Cari kabar"
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Cari wilayah atau peristiwa"
                maxLength={80}
              />
            </div>
            <div className="news-feed">
              {shown.map((a) => {
                const Icon =
                  category(a) === 'earthquake'
                    ? Activity
                    : category(a) === 'landslide'
                      ? MoveDownRight
                      : Mountain
                return (
                  <Link to={`/kabar/${a.id}`} className="news-card" key={a.id}>
                    <div className="news-kind">
                      <span>
                        <Icon className="size-4" />
                        {LABELS[a.source_type]}
                      </span>
                      <ArrowUpRight className="size-4" />
                    </div>
                    <h2>{a.title}</h2>
                    <p className="line-clamp-3">{a.excerpt}</p>
                    <div className="news-time">
                      <Clock3 className="size-3.5" />
                      <span>{formatWaktu(a.source_issued_at)}</span>
                      <code>{a.short_code}</code>
                    </div>
                  </Link>
                )
              })}
            </div>
            {shown.length === 0 && (
              <div className="panel mt-5">
                <h2 className="font-bold">Belum ada kabar yang sesuai</h2>
                <p className="mt-2 text-sm text-batu">
                  Coba jenis bencana atau kata pencarian lain.
                </p>
              </div>
            )}
            <DataSource
              attribution={q.data?.attribution}
              simulated={q.data?.simulated}
            />
          </section>
          <aside className="news-map">
            <OperationalMap
              points={shown.flatMap((a) =>
                a.location
                  ? [{ name: a.location.label ?? a.title, ...a.location }]
                  : [],
              )}
            />
            <p className="mt-3 text-xs text-batu">
              Titik ditampilkan jika koordinat tersedia pada laporan.
            </p>
          </aside>
        </div>
      </DataState>
    </Screen>
  )
}
