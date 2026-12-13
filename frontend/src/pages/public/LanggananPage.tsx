import { useState } from 'react'
import { useParams } from 'react-router'
import { BellRing, Check, Info, MapPin, Rss, Smartphone } from 'lucide-react'
import { API_BASE_URL, API_MODE } from '../../api/config'
import { useData } from '../../api/operations'
import type { Region, Subscription } from '../../api/types'
import { QrCode } from '../../components/QrCode'
import { DataState, Notice, Panel, Screen } from '../../components/Workspace'

// Feed per kecamatan (PRD F16) untuk BPBD, radio komunitas, atau aplikasi lain.
const FEEDS = [
  { ext: 'rss', label: 'RSS' },
  { ext: 'cap.xml', label: 'CAP 1.2' },
  { ext: 'geojson', label: 'GeoJSON' },
] as const

export default function LanggananPage() {
  const { regionId } = useParams()
  const [province, setProvince] = useState('34')
  const [city, setCity] = useState('3404')
  const [selection, setDistrict] = useState(regionId ?? '')
  const provinces = useData<Region[]>('/api/public/regions/provinces')
  const cities = useData<Region[]>(
    `/api/public/regions/provinces/${province}/cities`,
    Boolean(province),
  )
  const districts = useData<Region[]>(
    `/api/public/regions/cities/${city}/districts`,
    Boolean(city),
  )
  const district = selection || districts.data?.data.find((r) => r.name.toLowerCase() === 'cangkringan')?.id ||
    districts.data?.data[0]?.id || ''
  const q = useData<Subscription>(
    `/api/public/subscribe/${district}`,
    Boolean(district),
  )
  const s = q.data?.data
  const districtName =
    districts.data?.data.find((r) => r.id === district)?.name ?? s?.region.name
  return (
    <Screen
      title="Langganan kabar"
      subtitle="Informasi sesuai wilayah yang Anda pilih"
    >
      <div className="subscription-layout">
        <div>
          <Panel>
            <div className="region-step">
              <span>1</span>
              <h2>Pilih wilayah</h2>
            </div>
            <label htmlFor="province">Provinsi</label>
            <select
              id="province"
              value={province}
              onChange={(e) => {
                setProvince(e.target.value)
                setCity('')
                setDistrict('')
              }}
            >
              {provinces.data?.data.map((r) => (
                <option value={r.id} key={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
            <label className="mt-5" htmlFor="city">
              Kabupaten/kota
            </label>
            <select
              id="city"
              value={city}
              disabled={!province}
              onChange={(e) => {
                setCity(e.target.value)
                setDistrict('')
              }}
            >
              <option value="">Pilih kabupaten/kota</option>
              {cities.data?.data.map((r) => (
                <option value={r.id} key={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
            <label className="mt-5" htmlFor="sub-district">
              Kecamatan
            </label>
            <select
              id="sub-district"
              value={district}
              disabled={!city}
              onChange={(e) => setDistrict(e.target.value)}
            >
              <option value="">Pilih kecamatan</option>
              {districts.data?.data.map((r) => (
                <option value={r.id} key={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
            {districtName && (
              <div className="region-trail">
                <MapPin aria-hidden="true" />
                <span className="min-w-0 flex-1">
                  <strong>{districtName}</strong>
                  <small>
                    {cities.data?.data.find((r) => r.id === city)?.name} ·{' '}
                    {provinces.data?.data.find((r) => r.id === province)?.name}
                  </small>
                </span>
                <Check aria-hidden="true" />
              </div>
            )}
            {(provinces.error || cities.error || districts.error) && (
              <Notice>
                Daftar wilayah belum dapat dimuat. Coba muat ulang.
              </Notice>
            )}
          </Panel>
          <div className="subscription-help">
            <Smartphone aria-hidden="true" />
            <p>
              Gunakan aplikasi ntfy dari F-Droid dan pilih server yang diberikan
              petugas.
            </p>
          </div>
        </div>
        <div>
          {district ? (
            <DataState pending={q.isPending} error={q.error}>
              {s && (
                <section className="subscription-card">
                  <div className="subscription-card-head">
                    <BellRing aria-hidden="true" />
                    <p>Topik wilayah</p>
                    <h2>{districtName}</h2>
                    <code>{s.topic}</code>
                  </div>
                  <div className="subscription-card-body">
                    <figure>
                      <QrCode
                        value={s.ntfy_url || s.topic}
                        label={`QR topik ${s.topic}`}
                      />
                      <figcaption>Pindai topik wilayah pilihan</figcaption>
                    </figure>
                    {s.ntfy_url ? (
                      <a className="btn w-full" href={s.ntfy_url}>
                        <Smartphone aria-hidden="true" />
                        Buka di aplikasi ntfy
                      </a>
                    ) : (
                      <Notice>
                        Mode contoh. Di server Gethok Tular, tombol di sini
                        langsung membuka aplikasi ntfy.
                      </Notice>
                    )}
                    <details className="source-details mt-5">
                      <summary>Contoh notifikasi</summary>
                      <pre className="mt-3 whitespace-pre-wrap rounded-xl bg-abu p-3 font-mono text-xs leading-relaxed">
                        [Gunung Merapi] Laporan Aktivitas 12/12 06:00 WIB{'\n'}
                        Lihat rekomendasi lengkap pada halaman kabar.{'\n'}
                        Sumber: MAGMA Indonesia, PVMBG · Bukan kanal peringatan
                        resmi PVMBG
                      </pre>
                    </details>
                    <div className="feed-links">
                      <p>Feed untuk sistem lain</p>
                      <ul>
                        {FEEDS.map((f) => (
                          <li key={f.ext}>
                            {API_MODE === 'live' ? (
                              <a href={`${API_BASE_URL}/api/public/feeds/${district}.${f.ext}`}>
                                <Rss aria-hidden="true" />
                                {f.label}
                              </a>
                            ) : (
                              <span>
                                <Rss aria-hidden="true" />
                                {f.label}
                              </span>
                            )}
                          </li>
                        ))}
                      </ul>
                      {API_MODE !== 'live' && <small>Tersedia di server Gethok Tular.</small>}
                    </div>
                  </div>
                </section>
              )}
            </DataState>
          ) : (
            <section className="empty-state">
              <span className="empty-state-icon">
                <MapPin aria-hidden="true" />
              </span>
              <h2>Pilih kecamatan</h2>
              <p>Topik kabar mengikuti wilayah yang dipilih.</p>
            </section>
          )}
          <p className="calc-label mt-4">
            <Info aria-hidden="true" />
            Gethok Tular bukan kanal peringatan resmi PVMBG.
          </p>
        </div>
      </div>
    </Screen>
  )
}
