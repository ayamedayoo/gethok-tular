import { useMemo, useState } from 'react'
import { CarFront, Footprints, Play, Timer, Users } from 'lucide-react'
import { useData, usePost } from '../../api/operations'
import type { GladiCalibration, GladiResult, HazardZone, Shelter } from '../../api/types'
import { useAuth } from '../../auth/context'
import { OperationalMap, type MapPoint } from '../../components/map/OperationalMap'
import { Notice, Panel, Screen } from '../../components/Workspace'

const MODES = [
  { value: 'foot', label: 'Jalan kaki', icon: Footprints },
  { value: 'car', label: 'Kendaraan', icon: CarFront },
] as const

const minutes = (m: number | null) => (m == null ? '—' : m.toLocaleString('id-ID'))

export default function GladiPage() {
  const { can } = useAuth()
  const [mode, setMode] = useState<'foot' | 'car'>('foot')
  const [reaction, setReaction] = useState('')
  const calib = useData<GladiCalibration>(`/api/ops/gladi/calibration?volcano_code=MER&mode=${mode}`, true, 30_000)
  const zones = useData<HazardZone[]>('/api/ops/zones')
  const shelters = useData<Shelter[]>('/api/public/shelters')
  const run = usePost<GladiResult>('/api/ops/gladi')
  const r = run.data?.data
  const c = calib.data?.data
  const defaultMin = c ? +(c.reaction_median_s / 60).toFixed(1) : 5

  const lines = useMemo(
    () =>
      (r?.busiest_segments ?? []).map((s, i) => ({
        id: `seg-${i}`,
        geometry: s.geometry,
        label: i === 0 ? `${s.peak_load_pct}%` : undefined,
        strength: s.peak_load_pct / 150,
      })),
    [r],
  )
  const points = useMemo<MapPoint[]>(
    () =>
      (shelters.data?.data ?? [])
        .filter((s) => !s.in_zone)
        .map((s) => ({
          name: s.name,
          lat: s.lat,
          lng: s.lng,
          kind: 'shelter',
          warning: Boolean(r?.over_capacity.some((o) => o.shelter_id === s.id)),
        })),
    [shelters.data, r],
  )

  function start() {
    const value = reaction.trim() === '' ? null : Number(reaction.replace(',', '.'))
    run.mutate({
      volcano_code: 'MER',
      mode,
      reaction_median_min: value != null && Number.isFinite(value) ? value : null,
      seed: 7,
    })
  }

  return (
    <Screen title="Gladi digital" subtitle="Latihan evakuasi di komputer untuk perencanaan, bukan prediksi">
      <div className="split">
        <div className="location-map">
          <OperationalMap zones={zones.data?.data ?? []} lines={lines} points={points} />
          {r && (
            <p className="calc-label mt-3">
              Garis tebal: ruas terpadat hasil gladi. {r.attribution}
            </p>
          )}
        </div>

        <Panel>
          <fieldset>
            <legend className="mb-3 text-xs font-bold text-batu">Moda evakuasi</legend>
            <div className="route-modes gladi-modes">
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

          <label htmlFor="gladi-reaction" className="mt-5">Waktu reaksi median (menit)</label>
          <input
            id="gladi-reaction"
            inputMode="decimal"
            placeholder={defaultMin.toLocaleString('id-ID')}
            value={reaction}
            onChange={(e) => setReaction(e.target.value)}
          />
          {c && (
            <p className={`gladi-calib ${c.source === 'data_checkin' ? 'is-calibrated' : ''}`}>
              <Timer aria-hidden="true" />
              {c.source === 'data_checkin'
                ? `Dikalibrasi dari ${c.n} check-in latihan: ${defaultMin.toLocaleString('id-ID')} menit.`
                : 'Asumsi 5 menit. Kalibrasi otomatis setelah ada cukup check-in latihan.'}
            </p>
          )}

          <button className="btn mt-5 w-full" disabled={!can('bpbd') || run.isPending} onClick={start}>
            <Play aria-hidden="true" />
            {run.isPending ? 'Menjalankan gladi…' : 'Jalankan gladi'}
          </button>
          {run.error && <Notice>{run.error.message}</Notice>}

          {r && (
              <section className="gladi-result" aria-live="polite">
                <p className="gladi-label">{r.label}</p>
                <div className="gladi-times">
                  {[
                    { k: '50% tiba', v: r.evacuation_minutes.p50 },
                    { k: '90% tiba', v: r.evacuation_minutes.p90 },
                    { k: 'Semua tiba', v: r.evacuation_minutes.p100 },
                  ].map((t) => (
                    <div key={t.k}>
                      <span>{t.k}</span>
                      <strong>
                        {minutes(t.v)}
                        <small> mnt</small>
                      </strong>
                    </div>
                  ))}
                </div>
                <p className="road-meta mt-3 flex items-center gap-2">
                  <Users className="size-4" aria-hidden="true" />
                  {r.people.toLocaleString('id-ID')} warga · {r.households.toLocaleString('id-ID')} KK sintetis di{' '}
                  {r.zones.map((z) => z.label).join(', ')}
                </p>
                {(r.unreachable_people > 0 || r.not_arrived_people > 0) && (
                  <Notice>
                    {r.unreachable_people > 0 && `${r.unreachable_people} warga tidak terhubung ke jalan menuju pengungsian. `}
                    {r.not_arrived_people > 0 && `${r.not_arrived_people} warga belum tiba sampai batas waktu gladi.`}
                  </Notice>
                )}

                <h3 className="road-heading mt-6">Ruas terpadat</h3>
                <ol className="gladi-list">
                  {r.busiest_segments.map((s, i) => (
                    <li key={i}>
                      <div>
                        <strong>{s.name}</strong>
                        <small>
                          {s.length_m.toLocaleString('id-ID')} m · puncak {s.peak_people.toLocaleString('id-ID')} orang
                        </small>
                      </div>
                      <span className={s.peak_load_pct > 100 ? 'is-over' : ''}>{s.peak_load_pct}%</span>
                    </li>
                  ))}
                </ol>

                <h3 className="road-heading mt-6">Pengungsian tujuan</h3>
                <ul className="gladi-list">
                  {r.shelters.map((s) => (
                    <li key={s.shelter_id}>
                      <div>
                        <strong>{s.name}</strong>
                        <small>
                          {s.occupied_now} terisi + {s.arrivals.toLocaleString('id-ID')} datang · kapasitas {s.capacity}
                        </small>
                      </div>
                      <span className={s.over_capacity ? 'is-over' : ''}>
                        {s.over_capacity ? `+${s.excess.toLocaleString('id-ID')}` : 'Cukup'}
                      </span>
                    </li>
                  ))}
                </ul>
                {r.over_capacity.length > 0 && (
                  <Notice>
                    Siapkan pengungsian cadangan untuk {r.over_capacity.map((s) => s.name).join(', ')} sebelum evakuasi
                    sungguhan.
                  </Notice>
                )}
                <p className="calc-label mt-4">
                  Model agen per KK di atas graf jalan OpenStreetMap. Hitungan Gethok Tular, bukan data resmi PVMBG.
                </p>
              </section>
            )}
        </Panel>
      </div>
    </Screen>
  )
}
