import { ArrowUpRight, Layers, LocateFixed } from 'lucide-react'
import { Link } from 'react-router'
import { useData } from '../../../api/operations'
import type { AlertSummary, AlertType } from '../../../api/types'
import { AlertKind } from '../../../components/AlertKind'
import { formatWaktu } from '../../../lib/time'

const GROUPS: { title: string; types: AlertType[]; sample: AlertType }[] = [
  { title: 'Gempa & tsunami', types: ['EQ'], sample: 'EQ' },
  { title: 'Gerakan tanah', types: ['GM'], sample: 'GM' },
]

/**
 * Beranda bukan hanya gunung api: laporan gempa/tsunami dan gerakan tanah terbaru dari MAGMA
 * ditampilkan di sini, satu kartu per jenis, dengan teks sumber apa adanya.
 */
export function HazardNews() {
  const q = useData<AlertSummary[]>('/api/public/alerts?limit=50', true, 30000)
  const all = q.data?.data ?? []
  return (
    <section className="hazard-news" aria-labelledby="hazard-news-title" data-tur="kabar">
      <div className="section-title">
        <h2 id="hazard-news-title">Gempa, tsunami &amp; gerakan tanah</h2>
        <Link to="/kabar" className="text-action">
          Semua kabar
          <ArrowUpRight aria-hidden="true" />
        </Link>
      </div>
      <div className="hazard-news-grid">
        {GROUPS.map((g) => {
          const latest = all.find((a) => g.types.includes(a.source_type))
          return latest ? (
            <Link key={g.title} to={`/kabar/${latest.id}`} className="hazard-news-card lift">
              <AlertKind type={latest.source_type} iconOnly />
              <div>
                <small>{g.title}</small>
                <strong>{latest.title}</strong>
                <span>{formatWaktu(latest.source_issued_at)}</span>
              </div>
              <code>{latest.short_code}</code>
            </Link>
          ) : (
            <div key={g.title} className="hazard-news-card is-empty">
              <AlertKind type={g.sample} iconOnly />
              <div>
                <small>{g.title}</small>
                <strong>{q.isLoading ? 'Memuat…' : 'Belum ada laporan terbaru'}</strong>
              </div>
            </div>
          )
        })}
      </div>
      <p className="hazard-news-note">
        <LocateFixed aria-hidden="true" />
        <span>
          <Link to="/lokasi">Cek lokasi</Link> menampilkan zona gunung api, gerakan tanah, gempa, dan
          tsunami di titikmu.
        </span>
        <Layers aria-hidden="true" />
        <span>Peta KRB dan potensi tsunami ada di tombol Lapisan.</span>
      </p>
    </section>
  )
}
