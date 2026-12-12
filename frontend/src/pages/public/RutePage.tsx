import { useState } from 'react'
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

export default function RutePage() {
  const [to, setTo] = useState('wukirsari')
  const [mode, setMode] = useState<TravelMode>('foot')
  const [blocked, setBlocked] = useState(false)
  const q = useData<RouteResult>(
    `/api/public/route?from=-7.583859,110.457745&to=${to}&mode=${mode}&blocked=${blocked}`,
    true,
    15000,
  )
  const zones = useData<HazardZone[]>('/api/public/zones')
  const shelters = useData<Shelter[]>('/api/public/shelters')
  const r = q.data?.data
  const dest = shelters.data?.data.find((s) => s.id === to)
  return (
    <Screen
      title="Rute evakuasi"
      subtitle="Rute contoh dari titik kumpul Kalitengah Lor"
    >
      <div className="split">
        <div>
          <OperationalMap
            zones={zones.data?.data ?? []}
            route={r?.geometry}
            points={
              dest
                ? [
                    {
                      name: 'Kalitengah Lor',
                      lat: -7.5838586,
                      lng: 110.4577446,
                    },
                    { ...dest, kind: 'shelter' },
                  ]
                : []
            }
          />
          <p className="mt-3 text-xs text-batu">
            Geometri jalan © OpenStreetMap contributors. Rute contoh tersimpan
            untuk wilayah demo.
          </p>
        </div>
        <Panel title="Tujuan pengungsian">
          <label htmlFor="route-to">Pengungsian</label>
          <select
            id="route-to"
            value={to}
            onChange={(e) => setTo(e.target.value)}
          >
            {shelters.data?.data
              .filter((s) => !s.in_zone && s.id !== 'glagaharjo')
              .map((s) => (
                <option value={s.id} key={s.id}>
                  {s.name}
                </option>
              ))}
          </select>
          <fieldset className="my-5">
            <legend className="mb-2 text-sm font-semibold">
              Moda perjalanan
            </legend>
            <div className="flex gap-2">
              {(
                [
                  ['foot', 'Jalan kaki'],
                  ['motor', 'Motor'],
                  ['car', 'Mobil'],
                ] as const
              ).map(([value, label]) => (
                <button
                  type="button"
                  key={value}
                  aria-pressed={mode === value}
                  className={mode === value ? 'btn' : 'btn-secondary'}
                  onClick={() => setMode(value)}
                >
                  {label}
                </button>
              ))}
            </div>
          </fieldset>
          {dest && (
            <Occupancy occupied={dest.occupied} capacity={dest.capacity} />
          )}
          {dest && dest.occupied / dest.capacity > 0.9 && (
            <Notice>
              Pengungsian padat. Pertimbangkan Barak Pengungsian Wukirsari.
            </Notice>
          )}
          <DataState pending={q.isPending} error={q.error}>
            {r && (
              <>
                <p className="mt-5 text-3xl font-extrabold tabular">
                  {Math.ceil(r.duration_s / 60)} menit{' '}
                  <span className="text-base text-batu">
                    · {(r.distance_m / 1000).toFixed(1)} km
                  </span>
                </p>
                <p className="mt-2 text-sm font-semibold">{r.note}</p>
                <p className="mt-2 text-xs text-batu">
                  Jarak dan waktu merupakan hitungan rute contoh Gethok Tular.
                  Verifikasi kondisi jalan bersama petugas.
                </p>
                <ol className="mt-5 list-inside list-decimal space-y-2 text-sm">
                  {r.instructions.map((step, i) => (
                    <li key={i}>
                      {step.text} · {step.distance_m} m
                    </li>
                  ))}
                </ol>
                <DataSource
                  attribution={q.data?.attribution}
                  simulated={q.data?.simulated}
                />
              </>
            )}
          </DataState>
          <label className="mt-5 flex items-center gap-2">
            <input
              type="checkbox"
              checked={blocked}
              onChange={(e) => setBlocked(e.target.checked)}
            />
            Uji kondisi jalan putus pada data contoh
          </label>
        </Panel>
      </div>
    </Screen>
  )
}
