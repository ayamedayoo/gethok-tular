import { useCallback, useState } from 'react'
import {
  ArrowRight,
  Bell,
  Info,
  LocateFixed,
  MapPin,
  Route,
} from 'lucide-react'
import { Link } from 'react-router'
import { useData } from '../../api/operations'
import type { HazardZone, LocationCheck, VolcanoSummary } from '../../api/types'
import { OperationalMap } from '../../components/map/OperationalMap'
import {
  DataSource,
  DataState,
  Notice,
  Screen,
} from '../../components/Workspace'
import { LevelBlock } from '../../components/LevelBadge'
import { DistanceScale } from '../../components/DistanceScale'
import { HazardCard } from '../../components/HazardCard'
import { distanceKm, insideZone } from '../../lib/geo'

export default function LokasiPage() {
  const [point, setPoint] = useState<{ lat: number; lng: number } | null>(null)
  const [error, setError] = useState('')
  const [locating, setLocating] = useState(false)
  const choose = useCallback((lat: number, lng: number) => {
    setPoint({ lat: Number(lat.toFixed(3)), lng: Number(lng.toFixed(3)) })
    setError('')
  }, [])
  const q = useData<LocationCheck>(
    `/api/public/location-check?lat=${point?.lat ?? ''}&lng=${point?.lng ?? ''}`,
    Boolean(point),
    60000,
  )
  const zones = useData<HazardZone[]>('/api/public/zones', true, 60000)
  const volcanoes = useData<VolcanoSummary[]>(
    '/api/public/volcanoes',
    true,
    60000,
  )
  const d = q.data?.data
  const volcano = volcanoes.data?.data.find(
    (v) =>
      v.name.toLocaleUpperCase() ===
      d?.hazard.volcano?.namobj.toLocaleUpperCase(),
  )
  const available = zones.data?.data ?? []
  const inZone = point
    ? available.find((z) => insideZone(point.lat, point.lng, z.geometry))
    : undefined
  const radiusZone =
    inZone ??
    available.find(
      (z) => z.volcano_code === volcano?.code && z.kind === 'official_rek',
    )
  const distance = d && volcano ? distanceKm(d.point, volcano) : null
  const zoneKnown = !zones.error && available.length > 0

  function locate() {
    if (!navigator.geolocation) {
      setError('Perangkat tidak mendukung lokasi. Pilih titik pada peta.')
      return
    }
    setLocating(true)
    navigator.geolocation.getCurrentPosition(
      (p) => {
        choose(p.coords.latitude, p.coords.longitude)
        setLocating(false)
      },
      () => {
        setError(
          'Lokasi tidak dapat diakses. Izinkan akses lokasi atau pilih titik pada peta.',
        )
        setLocating(false)
      },
      { timeout: 10000 },
    )
  }
  return (
    <Screen
      title="Cek lokasi saya"
      subtitle="Peta, lokasi perangkat, atau pilih kecamatan"
    >
      <div className="location-layout">
        <aside className="location-map" id="peta-lokasi">
          <OperationalMap
            zones={available}
            points={
              point ? [{ ...point, name: 'Lokasi saya', kind: 'location' }] : []
            }
            onPoint={choose}
          />
          <p className="calc-label mt-3">
            <Info aria-hidden="true" />
            Lokasi dibulatkan ±100 m. Koordinat asli tidak disimpan.
          </p>
        </aside>
        <div>
          <details className="location-controls" open={!d}>
            <summary>
              <MapPin aria-hidden="true" />
              <span>{d ? 'Ubah titik lokasi' : 'Tentukan titikmu'}</span>
            </summary>
            <div className="location-controls-top">
              <button
                className="btn-secondary w-full"
                disabled={locating}
                onClick={locate}
              >
                <LocateFixed aria-hidden="true" />
                {locating ? 'Mencari lokasi…' : 'Gunakan lokasi HP'}
              </button>
            </div>
            <label htmlFor="district">Pilih kecamatan contoh</label>
            <select
              id="district"
              defaultValue=""
              onChange={(e) => e.target.value && choose(-7.584, 110.458)}
            >
              <option value="">Pilih wilayah</option>
              <option value="3404070">
                Cangkringan · Sleman
              </option>
            </select>
            {error && <Notice>{error}</Notice>}
          </details>
          {point ? (
            <DataState pending={q.isPending} error={q.error}>
              {d && (
                <>
                  <section aria-label="Hasil cek lokasi">
                    <div className="location-status">
                      <p>
                        {d.district?.name ??
                          d.hazard.kab_kota ??
                          'Titik pilihan pada peta'}
                      </p>
                      <h2>
                        {!zoneKnown
                          ? 'Informasi zona belum tersedia'
                          : inZone
                            ? inZone.kind === 'official_rek'
                              ? 'Titik berada di dalam zona'
                              : 'Titik di dalam zona kerja'
                            : 'Titik berada di luar zona yang tersedia'}
                      </h2>
                      {volcano && (
                        <div className="location-status-level">
                          <LevelBlock level={volcano.level} size="sm" />
                          <span>
                            {volcano.name} · {volcano.level_text}
                          </span>
                        </div>
                      )}
                    </div>
                    <div className="location-distance">
                      <div className="location-distance-number">
                        <strong>
                          {distance == null
                            ? '—'
                            : distance.toLocaleString('id-ID', {
                                minimumFractionDigits: 1,
                                maximumFractionDigits: 1,
                              })}
                          {distance != null && (
                            <span className="ml-1 text-2xl"> km</span>
                          )}
                        </strong>
                        <span>
                          {volcano
                            ? `dari puncak ${volcano.name}`
                            : 'Jarak belum tersedia'}
                        </span>
                      </div>
                      {distance != null && (
                        <DistanceScale
                          distance={distance}
                          radius={radiusZone?.radius_km ?? null}
                          working={radiusZone?.kind !== 'official_rek'}
                        />
                      )}
                      <p className="calc-label mt-3">
                        <Info aria-hidden="true" />
                        Jarak dan posisi zona dihitung Gethok Tular. Hasil
                        mengikuti geometri dan data yang tersedia.
                      </p>
                    </div>
                    <DataSource
                      attribution={q.data?.attribution}
                      simulated={q.data?.simulated}
                    />
                    <a className="text-action mt-2" href="#peta-lokasi">
                      <MapPin aria-hidden="true" />
                      Lihat titik pada peta
                    </a>
                  </section>
                  <div className="location-actions">
                    <Link className="btn" to={`/rute?lat=${d.point.lat}&lng=${d.point.lng}`}>
                      <Route aria-hidden="true" />
                      Rute evakuasi
                    </Link>
                    <Link className="btn-secondary" to="/langganan">
                      <Bell aria-hidden="true" />
                      Langganan
                    </Link>
                  </div>
                  <div className="section-title">
                    <h2>Bahaya di titikmu</h2>
                    <span>4 jenis</span>
                  </div>
                  <div className="hazard-stack">
                    <HazardCard
                      kind="volcano"
                      text={d.hazard.volcano?.remark}
                    />
                    <HazardCard
                      kind="ground"
                      text={d.hazard.ground_movement?.unsur}
                    />
                    <HazardCard
                      kind="earthquake"
                      text={d.hazard.earthquake?.namobj}
                    />
                    <HazardCard
                      kind="tsunami"
                      text={d.hazard.tsunami?.namobj}
                    />
                  </div>
                  {d.alerts.map((a) => (
                    <Link
                      key={a.id}
                      className="related-alert lift"
                      to={`/kabar/${a.id}`}
                    >
                      <Bell className="size-5 shrink-0" aria-hidden="true" />
                      <span>
                        <small>Kabar terkait wilayah</small>
                        <strong>{a.title}</strong>
                      </span>
                      <ArrowRight
                        className="size-4 shrink-0"
                        aria-hidden="true"
                      />
                    </Link>
                  ))}
                </>
              )}
            </DataState>
          ) : (
            <section className="empty-state">
              <span className="empty-state-icon">
                <LocateFixed aria-hidden="true" />
              </span>
              <h2>Pilih lokasi untuk mulai</h2>
              <p>Ketuk peta atau gunakan lokasi perangkat.</p>
            </section>
          )}
        </div>
      </div>
    </Screen>
  )
}
