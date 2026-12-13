import { useState } from 'react'
import { Link } from 'react-router'
import {
  Activity,
  ArrowUpRight,
  Clock3,
  Info,
  Mountain,
  Search,
  TrendingDown,
} from 'lucide-react'
import { useData } from '../../api/operations'
import { useVolcano, useVolcanoes } from '../../api/queries'
import type { AlertSummary } from '../../api/types'
import { DataSource, DataState, Screen } from '../../components/Workspace'
import { OperationalMap } from '../../components/map/OperationalMap'
import { AlertKind } from '../../components/AlertKind'
import { LevelBlock } from '../../components/LevelBadge'
import { formatWaktu } from '../../lib/time'

const FILTERS = [
  { id: 'all', title: 'Semua kabar', icon: Activity },
  { id: 'volcano', title: 'Gunung api', icon: Mountain },
  { id: 'earthquake', title: 'Gempa & tsunami', icon: Activity },
  { id: 'landslide', title: 'Gerakan tanah', icon: TrendingDown },
] as const
const category = (a: AlertSummary) =>
  a.source_type === 'EQ'
    ? 'earthquake'
    : a.source_type === 'GM'
      ? 'landslide'
      : 'volcano'

export default function KabarListPage() {
  const [filter, setFilter] = useState('all')
  const [search, setSearch] = useState('')
  const q = useData<AlertSummary[]>('/api/public/alerts?limit=50', true, 30000)
  const volcanoes = useVolcanoes()
  const all = q.data?.data ?? []
  const shown = all.filter(
    (a) =>
      (filter === 'all' || category(a) === filter) &&
      (a.title + a.excerpt).toLowerCase().includes(search.toLowerCase()),
  )
  const featured = shown[0]
  const volcano = volcanoes.data?.data.find(
    (v) => v.code === featured?.volcano_code,
  )
  const detail = useVolcano(volcano?.code)
  const radius =
    detail.data?.data.zone_mismatch?.var_radius_km ??
    (detail.data?.data.official_zone?.RADUM != null
      ? detail.data.data.official_zone.RADUM / 1000
      : null)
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
            <Icon aria-hidden="true" />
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
              <Search className="size-4 shrink-0" aria-hidden="true" />
              <input
                aria-label="Cari kabar"
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Cari wilayah atau peristiwa"
                maxLength={80}
              />
            </div>
            {featured ? (
              <>
                <Link to={`/kabar/${featured.id}`} className="news-card lift">
                  <div className="news-feature">
                    <div>
                      <span className="feature-tag">
                        <Clock3 className="size-3.5" aria-hidden="true" />
                        Sorotan laporan
                      </span>
                      <strong className="feature-name">
                        {volcano?.name ??
                          (category(featured) === 'earthquake'
                            ? 'Gempa & tsunami'
                            : category(featured) === 'landslide'
                              ? 'Gerakan tanah'
                              : 'Informasi kebencanaan')}
                      </strong>
                      <p className="feature-meta">
                        {formatWaktu(featured.source_issued_at)}
                      </p>
                    </div>
                    {volcano ? (
                      <LevelBlock level={volcano.level} size="lg" />
                    ) : (
                      <AlertKind type={featured.source_type} iconOnly />
                    )}
                  </div>
                  <div className="news-card-body">
                    <div className="news-card-top">
                      <AlertKind type={featured.source_type} />
                      <ArrowUpRight aria-hidden="true" />
                    </div>
                    <h2>{featured.title}</h2>
                    <div className="news-feature-stats">
                      <div>
                        <small>
                          {volcano ? 'Status sumber' : 'Jenis laporan'}
                        </small>
                        <strong>
                          {volcano?.level_text ??
                            (featured.source_type === 'EQ'
                              ? 'Gempa'
                              : featured.source_type === 'GM'
                                ? 'Gerakan tanah'
                                : 'Kebencanaan')}
                        </strong>
                      </div>
                      <div>
                        <small>
                          {radius == null
                            ? 'Lokasi laporan'
                            : detail.data?.data.zone_mismatch
                              ? 'Radius laporan'
                              : 'Radius zona'}
                        </small>
                        <strong>
                          {radius == null
                            ? (featured.location?.label ?? 'Lihat laporan')
                            : radius + ' km'}
                        </strong>
                      </div>
                      <div className="feature-code">
                        <small>Kode keaslian</small>
                        <strong className="font-mono">
                          {featured.short_code}
                        </strong>
                      </div>
                    </div>
                    <p className="line-clamp-2 teks-verbatim">
                      {featured.excerpt}
                    </p>
                    <span className="text-action mt-2">
                      Baca laporan lengkap
                      <ArrowUpRight aria-hidden="true" />
                    </span>
                  </div>
                </Link>
                <DataSource
                  attribution={q.data?.attribution}
                  simulated={q.data?.simulated}
                />
                {shown.length > 1 && (
                  <>
                    <div className="section-title">
                      <h2>Kabar lain</h2>
                      <span>{shown.length - 1} laporan</span>
                    </div>
                    <div className="news-feed">
                      {shown.slice(1).map((a) => (
                        <Link
                          key={a.id}
                          to={`/kabar/${a.id}`}
                          className="news-card news-compact lift"
                        >
                          <AlertKind type={a.source_type} iconOnly />
                          <div>
                            <h2>{a.title}</h2>
                            <small>{formatWaktu(a.source_issued_at)}</small>
                          </div>
                          <code>{a.short_code}</code>
                        </Link>
                      ))}
                    </div>
                  </>
                )}
              </>
            ) : (
              <section className="empty-state">
                <span className="empty-state-icon">
                  <Search aria-hidden="true" />
                </span>
                <h2>Belum ada kabar yang sesuai</h2>
                <p>Coba kata pencarian atau jenis bencana lain.</p>
              </section>
            )}
          </section>
          <aside className="news-map">
            <OperationalMap
              points={shown.flatMap((a) =>
                a.location
                  ? [{ name: a.location.label ?? a.title, ...a.location }]
                  : [],
              )}
            />
            <p className="news-map-note">
              <Info aria-hidden="true" />
              Titik ditampilkan jika koordinat laporan tersedia.
            </p>
          </aside>
        </div>
      </DataState>
    </Screen>
  )
}
