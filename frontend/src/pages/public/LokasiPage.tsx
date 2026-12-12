import { useCallback, useState } from 'react'
import { Link } from 'react-router'
import { useData } from '../../api/operations'
import type { HazardZone, LocationCheck, VolcanoSummary } from '../../api/types'
import { OperationalMap } from '../../components/map/OperationalMap'
import {
  DataSource,
  DataState,
  Notice,
  Panel,
  Screen,
} from '../../components/Workspace'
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
  const inZone =
    point &&
    zones.data?.data.some((z) => insideZone(point.lat, point.lng, z.geometry))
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
      subtitle="Pilih titik pada peta atau gunakan lokasi perangkat"
    >
      <div className="split">
        <div>
          <OperationalMap
            zones={zones.data?.data ?? []}
            points={
              point ? [{ ...point, name: 'Lokasi saya', kind: 'location' }] : []
            }
            onPoint={choose}
          />
          <p className="mt-2 text-xs text-batu">
            Lokasi dibulatkan ±100 m. Koordinat asli tidak disimpan.
          </p>
        </div>
        <Panel>
          <div className="flex flex-wrap gap-3">
            <button className="btn" disabled={locating} onClick={locate}>
              {locating ? 'Mencari lokasi…' : 'Gunakan lokasi HP'}
            </button>
          </div>
          <label className="mt-4" htmlFor="district">
            Pilih kecamatan contoh
          </label>
          <select
            id="district"
            defaultValue=""
            onChange={(e) => e.target.value && choose(-7.584, 110.458)}
          >
            <option value="">Pilih wilayah</option>
            <option value="3404070">
              DI Yogyakarta / Sleman / Cangkringan
            </option>
          </select>
          {error && <Notice>{error}</Notice>}
          {point ? (
            <DataState pending={q.isPending} error={q.error}>
              {d && (
                <>
                  <h2 className="mt-5 text-xl font-bold">
                    {zones.error || !zones.data?.data.length
                      ? 'Informasi zona belum tersedia'
                      : inZone
                        ? 'Titik berada di dalam zona'
                        : 'Titik berada di luar zona yang tersedia'}
                  </h2>
                  {volcano && (
                    <p className="mt-2 text-sm">
                      {distanceKm(d.point, volcano).toFixed(1)} km dari puncak{' '}
                      {volcano.name}.
                    </p>
                  )}
                  <p className="mt-2 text-xs text-batu">
                    Jarak dan posisi zona dihitung Gethok Tular. Hasil mengikuti
                    geometri dan data yang tersedia.
                  </p>
                  <div className="my-5 space-y-3">
                    {[
                      ['Gunung api', d.hazard.volcano?.remark],
                      ['Gerakan tanah', d.hazard.ground_movement?.unsur],
                      ['Gempa bumi', d.hazard.earthquake?.namobj],
                      ['Tsunami', d.hazard.tsunami?.namobj],
                    ].map(([name, text]) => (
                      <section
                        key={name}
                        className="border-t border-garis pt-3"
                      >
                        <h3 className="text-sm font-bold">{name}</h3>
                        <p className="mt-1 text-sm leading-relaxed text-batu">
                          {text ?? 'Tidak ada informasi pada titik ini.'}
                        </p>
                      </section>
                    ))}
                  </div>
                  <div className="flex flex-wrap gap-3">
                    <Link className="btn" to="/rute">
                      Lihat rute evakuasi
                    </Link>
                    <Link className="btn-secondary" to="/langganan">
                      Langganan kabar
                    </Link>
                  </div>
                  {d.alerts.map((a) => (
                    <Link
                      key={a.id}
                      className="mt-4 block rounded-panel bg-abu p-3 text-sm font-semibold"
                      to={`/kabar/${a.id}`}
                    >
                      {a.title}
                    </Link>
                  ))}
                  <DataSource
                    attribution={q.data?.attribution}
                    simulated={q.data?.simulated}
                  />
                </>
              )}
            </DataState>
          ) : (
            <p className="mt-6 text-sm text-batu">
              Pilih lokasi untuk melihat informasi kebencanaan.
            </p>
          )}
        </Panel>
      </div>
    </Screen>
  )
}
