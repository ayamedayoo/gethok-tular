import { useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import { API_MODE } from '../../api/config'
import {
  Bike,
  CarFront,
  Footprints,
  Info,
  MapPin,
  Navigation,
  Route,
} from 'lucide-react'
import { useData } from '../../api/operations'
import type {
  HazardZone,
  RouteResult,
  Shelter,
  TravelMode,
} from '../../api/types'
import { OperationalMap } from '../../components/map/OperationalMap'
import {
  DataSource,
  DataState,
  Notice,
  Occupancy,
  Panel,
  Screen,
} from '../../components/Workspace'

const MODES = [
  { value: 'foot', label: 'Jalan kaki', icon: Footprints },
  { value: 'motor', label: 'Motor', icon: Bike },
  { value: 'car', label: 'Mobil', icon: CarFront },
] as const
export default function RutePage() {
  const [params] = useSearchParams()
  const lat = params.has('lat') ? Number(params.get('lat')) : API_MODE === 'mock' ? -7.583859 : NaN
  const lng = params.has('lng') ? Number(params.get('lng')) : API_MODE === 'mock' ? 110.457745 : NaN
  const hasOrigin = Number.isFinite(lat) && Number.isFinite(lng) && lat >= -11 && lat <= 6 && lng >= 95 && lng <= 141
  const [to, setTo] = useState('auto')
  const [mode, setMode] = useState<TravelMode>('foot')
  const [blocked, setBlocked] = useState(false)
  const q = useData<RouteResult>(
    `/api/public/route?from=${lat.toFixed(3)},${lng.toFixed(3)}&to=${to}&mode=${mode}&blocked=${blocked}`,
    hasOrigin,
    15000,
  )
  const zones = useData<HazardZone[]>('/api/public/zones')
  const shelters = useData<Shelter[]>('/api/public/shelters')
  const r = q.data?.data
  const dest = shelters.data?.data.find((s) => s.id === (to === 'auto' ? r?.destination.shelter_id : to))
  return (
    <Screen
      title="Rute evakuasi"
      subtitle={API_MODE === 'mock' ? 'Rute contoh dari titik kumpul Kalitengah Lor' : 'Usulan rute dari titik yang dipilih'}
    >
      <div className="split">
        <div className="location-map">
          <OperationalMap
            zones={zones.data?.data ?? []}
            route={r?.geometry}
            points={
              dest && hasOrigin
                ? [
                    {
                      name: 'Titik awal',
                      lat,
                      lng,
                    },
                    { ...dest, kind: 'shelter' },
                  ]
                : []
            }
          />
          <p className="calc-label mt-3">
            <Info aria-hidden="true" />
            Geometri jalan © OpenStreetMap contributors. Rute contoh tersimpan
            untuk wilayah demo.
          </p>
        </div>
        <Panel>
          <div className="region-step">
            <span>
              <MapPin className="size-4" aria-hidden="true" />
            </span>
            <h2>Tujuan pengungsian</h2>
          </div>
          <label htmlFor="route-to">Pengungsian</label>
          <select
            id="route-to"
            value={to}
            onChange={(e) => setTo(e.target.value)}
          >
            <option value="auto">Pilih tujuan yang tersedia</option>
            {shelters.data?.data
              .filter((s) => !s.in_zone)
              .map((s) => (
                <option value={s.id} key={s.id}>
                  {s.name}
                </option>
              ))}
          </select>
          <fieldset className="my-5">
            <legend className="mb-3 text-xs font-bold text-batu">
              Moda perjalanan
            </legend>
            <div className="route-modes">
              {MODES.map(({ value, label, icon: Icon }) => (
                <button
                  type="button"
                  key={value}
                  aria-pressed={mode === value}
                  className="lift"
                  onClick={() => setMode(value)}
                >
                  <Icon aria-hidden="true" />
                  {label}
                </button>
              ))}
            </div>
          </fieldset>
          {dest && (
            <div className="flex flex-wrap items-center justify-between gap-3">
              <span className="text-xs font-semibold text-batu">
                Okupansi tujuan
              </span>
              <Occupancy occupied={dest.occupied} capacity={dest.capacity} />
            </div>
          )}
          {dest && dest.occupied / dest.capacity > 0.9 && (
            <Notice>
              Pengungsian padat. Pilih tujuan lain yang masih memiliki kapasitas.
            </Notice>
          )}
          {!hasOrigin && <Notice>
            Pilih titik awal melalui <Link to="/lokasi" className="underline">Cek lokasi</Link> untuk menghitung rute.
          </Notice>}
          <DataState pending={hasOrigin && q.isPending} error={q.error}>
            {r && (
              <>
                <div className="route-summary">
                  <p className="flex items-center gap-2">
                    <Navigation className="size-4" aria-hidden="true" />
                    Usulan perjalanan
                  </p>
                  <strong>
                    {Math.ceil(r.duration_s / 60)} <span>menit</span>
                  </strong>
                  <p className="flex items-center gap-2 text-base font-bold">
                    <Route className="size-4" aria-hidden="true" />
                    {(r.distance_m / 1000).toLocaleString('id-ID', {
                      maximumFractionDigits: 1,
                    })}{' '}
                    km · {r.destination.name}
                  </p>
                  <p>{r.note}</p>
                </div>
                <p className="calc-label">
                  <Info aria-hidden="true" />
                  Jarak dan waktu merupakan hitungan rute Gethok Tular.
                  Verifikasi kondisi jalan bersama petugas.
                </p>
                <DataSource
                  attribution={q.data?.attribution}
                  simulated={q.data?.simulated}
                />
                <div className="section-title">
                  <h2>Arah perjalanan</h2>
                  <span>{r.instructions.length} langkah</span>
                </div>
                <ol className="route-steps">
                  {r.instructions.map((step, i) => (
                    <li key={i}>
                      <b>{i + 1}</b>
                      <div>
                        <p className="text-sm font-semibold">{step.text}</p>
                        <small>
                          {step.distance_m.toLocaleString('id-ID')} m
                        </small>
                      </div>
                    </li>
                  ))}
                </ol>
              </>
            )}
          </DataState>
          {API_MODE === 'mock' && <details className="source-details mt-5">
            <summary>Kondisi jalan contoh</summary>
            <label className="mt-3">
              <input
                type="checkbox"
                checked={blocked}
                onChange={(e) => setBlocked(e.target.checked)}
              />
              Uji kondisi jalan putus pada data contoh
            </label>
          </details>}
        </Panel>
      </div>
    </Screen>
  )
}
