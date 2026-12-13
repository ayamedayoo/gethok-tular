import { useEffect, useMemo, useState } from 'react'
import {
  ArrowUpRight,
  Backpack,
  Bike,
  Car,
  Check,
  CircleHelp,
  Footprints,
  Route,
  X,
} from 'lucide-react'
import { API_MODE } from '../../api/config'
import { useData } from '../../api/operations'
import type { EdukasiContent, HazardZone, LatihanRoute, VolcanoLevel } from '../../api/types'
import { OperationalMap, type MapPoint } from '../../components/map/OperationalMap'
import { DataState, Notice, Panel, Screen } from '../../components/Workspace'
import { LEVEL_STYLE, ROMAWI } from '../../lib/levels'

const MODES = [
  { id: 'foot', label: 'Jalan kaki', icon: Footprints },
  { id: 'motor', label: 'Motor', icon: Bike },
  { id: 'car', label: 'Mobil', icon: Car },
] as const
type Mode = (typeof MODES)[number]['id']

/** Titik kumpul contoh di lereng Merapi; di server titik dipilih dengan klik peta. */
const SAMPLE_ORIGIN = { lat: -7.5838, lng: 110.4576 }
const BAG_KEY = 'gt-tas-siaga'

export default function BelajarPage() {
  const q = useData<EdukasiContent>('/api/public/edukasi', true, false)
  const content = q.data?.data
  return (
    <Screen title="Belajar siaga" subtitle="Arti status, tas siaga, kuis, dan latihan rute">
      <DataState pending={q.isPending} error={q.error}>
        {content && (
          <>
            <p className="learn-label">
              <CircleHelp aria-hidden="true" />
              <span>
                {content.label}{' '}
                <a href={content.rujukan_status} target="_blank" rel="noopener noreferrer">
                  Lihat status resmi di MAGMA
                  <ArrowUpRight aria-hidden="true" />
                </a>
              </span>
            </p>

            <section aria-labelledby="judul-tingkat" className="mt-6">
              <div className="section-title">
                <h2 id="judul-tingkat">Arti tingkat aktivitas gunung api</h2>
              </div>
              <div className="learn-levels">
                {content.tingkat_aktivitas.map((t) => {
                  const level = t.level as VolcanoLevel
                  return (
                    <article key={t.level} className="learn-level">
                      <div className="learn-level-head">
                        <span className={`learn-level-chip ${LEVEL_STYLE[level].fill}`}>{ROMAWI[level]}</span>
                        <h3>{t.status}</h3>
                      </div>
                      <p>{t.arti}</p>
                      <ul>
                        {t.yang_dilakukan.map((x) => (
                          <li key={x}>
                            <Check aria-hidden="true" />
                            {x}
                          </li>
                        ))}
                      </ul>
                    </article>
                  )
                })}
              </div>
            </section>

            <div className="learn-split mt-6">
              <BagChecklist items={content.tas_siaga} />
              <Quiz questions={content.kuis} />
            </div>

            <RouteDrill config={content.latihan_rute} />
          </>
        )}
      </DataState>
    </Screen>
  )
}

function BagChecklist({ items }: { items: EdukasiContent['tas_siaga'] }) {
  const [done, setDone] = useState<string[]>(() => {
    try {
      return JSON.parse(localStorage.getItem(BAG_KEY) ?? '[]') as string[]
    } catch {
      return []
    }
  })
  useEffect(() => {
    try {
      localStorage.setItem(BAG_KEY, JSON.stringify(done))
    } catch {
      /* penyimpanan peramban tidak tersedia: centang tetap berlaku selama halaman terbuka */
    }
  }, [done])
  const required = items.filter((i) => i.wajib)
  const ready = required.filter((i) => done.includes(i.item)).length
  const toggle = (item: string) =>
    setDone((cur) => (cur.includes(item) ? cur.filter((x) => x !== item) : [...cur, item]))
  return (
    <Panel title="Tas siaga keluarga">
      <div className="bag-progress">
        <Backpack aria-hidden="true" />
        <div>
          <strong className="tabular">
            {ready}/{required.length}
          </strong>
          <span> barang wajib siap</span>
          <i>
            <b style={{ width: `${(100 * ready) / Math.max(1, required.length)}%` }} />
          </i>
        </div>
      </div>
      {[true, false].map((wajib) => (
        <fieldset key={String(wajib)} className="bag-group">
          <legend>{wajib ? 'Wajib' : 'Bila ada'}</legend>
          {items
            .filter((i) => i.wajib === wajib)
            .map((i) => (
              <label key={i.item} className="bag-item">
                <input type="checkbox" checked={done.includes(i.item)} onChange={() => toggle(i.item)} />
                <span>{i.item}</span>
              </label>
            ))}
        </fieldset>
      ))}
      <p className="calc-label mt-3">Centang tersimpan di HP ini saja, tidak dikirim ke server.</p>
    </Panel>
  )
}

function Quiz({ questions }: { questions: EdukasiContent['kuis'] }) {
  const [answers, setAnswers] = useState<Record<number, number>>({})
  const answered = Object.keys(answers).length
  const correct = questions.filter((q, i) => answers[i] === q.jawaban).length
  return (
    <Panel title="Kuis singkat">
      <p className="quiz-score" role="status">
        {answered === questions.length
          ? `Benar ${correct} dari ${questions.length}.`
          : `${answered} dari ${questions.length} terjawab.`}
        {answered > 0 && (
          <button type="button" className="text-action" onClick={() => setAnswers({})}>
            Ulangi
          </button>
        )}
      </p>
      <ol className="quiz-list">
        {questions.map((q, i) => {
          const picked = answers[i]
          return (
            <li key={q.tanya} className="quiz-item">
              <p className="quiz-question">{q.tanya}</p>
              <div className="quiz-options" role="group" aria-label={q.tanya}>
                {q.pilihan.map((p, j) => {
                  const state =
                    picked == null ? '' : j === q.jawaban ? 'is-right' : j === picked ? 'is-wrong' : 'is-dim'
                  return (
                    <button
                      key={p}
                      type="button"
                      className={`quiz-option ${state}`}
                      disabled={picked != null}
                      aria-pressed={picked === j}
                      onClick={() => setAnswers((a) => ({ ...a, [i]: j }))}
                    >
                      {state === 'is-right' && <Check aria-hidden="true" />}
                      {state === 'is-wrong' && <X aria-hidden="true" />}
                      {p}
                    </button>
                  )
                })}
              </div>
              {picked != null && <p className="quiz-explain">{q.penjelasan}</p>}
            </li>
          )
        })}
      </ol>
    </Panel>
  )
}

function RouteDrill({ config }: { config: EdukasiContent['latihan_rute'] }) {
  const [radius, setRadius] = useState(config.radius_km.default)
  const [mode, setMode] = useState<Mode>('foot')
  const [origin, setOrigin] = useState(SAMPLE_ORIGIN)
  const [request, setRequest] = useState<string | null>(null)
  const result = useData<LatihanRoute>(request ?? '', Boolean(request), false)
  const r = result.data?.data
  const run = () =>
    setRequest(
      `${config.endpoint}?from=${origin.lat.toFixed(4)},${origin.lng.toFixed(4)}&volcano=MER&radius_km=${radius}&mode=${mode}`,
    )
  const zone = useMemo<HazardZone[]>(
    () =>
      r
        ? [
            {
              id: 'latihan',
              volcano_code: r.latihan.volcano.code,
              kind: 'manual',
              status: 'draf',
              label: 'Zona latihan (fiktif)',
              official_props: null,
              source_sentence: null,
              source_issued_at: null,
              radius_km: r.latihan.radius_km,
              geometry: r.latihan.zone,
              created_at: '',
              approved_at: null,
              simulated: true,
            },
          ]
        : [],
    [r],
  )
  const points: MapPoint[] = [{ name: 'Titik awal latihan', ...origin, kind: 'location' }]
  return (
    <section aria-labelledby="judul-latihan" className="mt-6">
      <div className="section-title">
        <h2 id="judul-latihan">Latihan rute keluar zona</h2>
      </div>
      <div className="split">
        <div className="location-map">
          <OperationalMap
            zones={zone}
            route={r?.geometry}
            points={points}
            onPoint={API_MODE === 'live' ? (lat, lng) => setOrigin({ lat, lng }) : undefined}
          />
        </div>
        <Panel>
          <p className="drill-label">LATIHAN · zona fiktif di sekitar Merapi</p>
          <p className="mt-2 text-sm text-batu">
            {config.keterangan}{' '}
            {API_MODE === 'live'
              ? 'Ketuk peta untuk memilih titik awal (maks. 25 km dari puncak).'
              : 'Mode contoh memakai titik kumpul Kalitengah Lor.'}
          </p>
          <label htmlFor="drill-radius" className="mt-5">
            Radius zona latihan: <strong className="tabular">{radius} km</strong>
          </label>
          <input
            id="drill-radius"
            type="range"
            min={config.radius_km.min}
            max={config.radius_km.max}
            step={1}
            value={radius}
            onChange={(e) => setRadius(Number(e.target.value))}
            className="drill-range"
          />
          <div className="route-modes mt-4" role="group" aria-label="Moda perjalanan">
            {MODES.map(({ id, label, icon: Icon }) => (
              <button key={id} type="button" aria-pressed={mode === id} onClick={() => setMode(id)}>
                <Icon aria-hidden="true" />
                {label}
              </button>
            ))}
          </div>
          <button type="button" className="btn mt-5 w-full" onClick={run} disabled={result.isFetching}>
            <Route aria-hidden="true" />
            {result.isFetching ? 'Menghitung…' : 'Coba latihan'}
          </button>
          {result.error && <Notice>{result.error.message}</Notice>}
          {r && (
            <div className="drill-result">
              <div className="drill-numbers">
                <div>
                  <small>Waktu tempuh</small>
                  <strong className="tabular">{Math.round(r.duration_s / 60)} mnt</strong>
                </div>
                <div>
                  <small>Jarak</small>
                  <strong className="tabular">{(r.distance_m / 1000).toFixed(1).replace('.', ',')} km</strong>
                </div>
              </div>
              <p className="mt-3 text-sm">
                Tujuan: <strong>{r.destination.name}</strong>
              </p>
              <p className="drill-note">{r.latihan.label}</p>
              {r.latihan.status_resmi_saat_ini && (
                <p className="mt-2 text-sm text-batu">
                  Status resmi {r.latihan.volcano.name} saat ini: {r.latihan.status_resmi_saat_ini}
                </p>
              )}
            </div>
          )}
        </Panel>
      </div>
    </section>
  )
}
