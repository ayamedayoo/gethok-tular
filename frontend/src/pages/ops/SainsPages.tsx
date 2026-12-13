import { useMemo, useState, type FormEvent, type ReactNode } from 'react'
import { Navigate } from 'react-router'
import { useMutation } from '@tanstack/react-query'
import type { ExpressionSpecification } from 'maplibre-gl'
import { Calculator, FileImage, RefreshCw, Upload } from 'lucide-react'
import { api } from '../../api/client'
import { useData } from '../../api/operations'
import { useVolcanoes } from '../../api/queries'
import {
  analyzeHelicorder,
  HELI_MAX_BYTES,
  HELI_TYPES,
  type AbuResult,
  type GuncanganResult,
  type HeliResult,
  type LaharLevel,
  type LaharResult,
  type RantaiResult,
  type SainsEnvelope,
  type SarResult,
} from '../../api/sains'
import { useAuth } from '../../auth/context'
import { DataState, Metric, Notice, Panel, Screen } from '../../components/Workspace'
import { formatJam, formatWaktu } from '../../lib/time'
import { SainsMap } from './sains/SainsMap'
import { ABU_COLORS, BASEMAP_SOURCES, MMI_COLORS, num, pct, SAINS_TABS } from './sains/constants'
import { EstimasiBanner, RoleGate, SainsSource, SainsTabs } from './sains/shared'

const SUBTITLE = 'Alat bantu perencanaan operator; bukan informasi resmi PVMBG'

function SainsScreen({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Screen title={title} subtitle={SUBTITLE}>
      <SainsTabs />
      {children}
    </Screen>
  )
}

function TableBox({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="overflow-auto" role="region" aria-label={label} tabIndex={0}>
      <table className="w-full text-left text-sm [&_td]:py-2 [&_td]:pr-3 [&_th]:pb-2 [&_th]:pr-3 [&_th]:text-xs [&_th]:text-batu [&_tr]:border-b [&_tr]:border-garis">
        {children}
      </table>
    </div>
  )
}

function VolcanoSelect({ id, value, onChange }: { id: string; value: string; onChange: (v: string) => void }) {
  const q = useVolcanoes()
  const list = q.data?.data ?? []
  return (
    <>
      <label htmlFor={id}>Gunung api</label>
      <select id={id} value={value} onChange={(e) => onChange(e.target.value)}>
        {!list.some((v) => v.code === value) && <option value={value}>{value}</option>}
        {list.map((v) => (
          <option key={v.code} value={v.code}>
            {v.name} ({v.code})
          </option>
        ))}
      </select>
    </>
  )
}

/** /ops/sains → modul pertama yang boleh dibuka peran ini. */
export function SainsIndexPage() {
  const { can } = useAuth()
  const first = SAINS_TABS.find((t) => can(...t.roles))
  return first ? <Navigate to={first.to} replace /> : <RoleGate roles={[]}>{null}</RoleGate>
}

// ============================ Hujan abu ============================
const ABU_LABEL: Record<string, string> = { tipis: 'Tipis', sedang: 'Sedang', tebal: 'Tebal' }

export function AbuPage() {
  const [hours, setHours] = useState(6)
  const q = useData<AbuResult>(`/api/public/sains/abu?vona=latest&hours=${hours}`, true, 300_000)
  const env = q.data as SainsEnvelope<AbuResult> | undefined
  const d = env?.data
  return (
    <SainsScreen title="Estimasi hujan abu">
      <RoleGate roles={['bpbd', 'desa', 'pengamat']}>
        <EstimasiBanner label={d?.label ?? env?.attribution?.label} />
        <DataState pending={q.isPending} error={q.error}>
          {d && (
            <div className="split">
              <div>
                <SainsMap
                  label="Peta estimasi sebaran hujan abu"
                  polygons={d.footprint}
                  legend={
                    <>
                      <p className="mb-1 font-bold">Kelas endapan relatif (estimasi)</p>
                      <ul className="flex flex-wrap gap-x-3 gap-y-1">
                        {(['tipis', 'sedang', 'tebal'] as const).map((k) => (
                          <li key={k} className="flex items-center gap-1.5">
                            <span className="inline-block size-3 rounded-sm border border-basal/40" style={{ background: ABU_COLORS[k] }} aria-hidden="true" />
                            {ABU_LABEL[k]}
                          </li>
                        ))}
                      </ul>
                    </>
                  }
                />
                <p className="mt-2 text-xs text-batu">
                  Kelas tipis/sedang/tebal relatif terhadap endapan terberat pada estimasi ini, bukan ketebalan dalam mm.
                </p>
              </div>
              <Panel title={`VONA ${d.vona.noticenumber ?? ''} · ${d.vona.gunung ?? ''}`}>
                <div className="grid grid-cols-2 gap-3">
                  <Metric label="Kecamatan terdampak (estimasi)" value={d.kecamatan.length} />
                  <Metric label="Puncak kolom abu (m dpl)" value={num(d.kolom_abu.puncak_m_dpl, 0)} />
                </div>
                <dl className="mt-4 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
                  <dt className="text-batu">VONA terbit</dt>
                  <dd>{d.vona.issued_utc ? formatWaktu(d.vona.issued_utc) : '—'}</dd>
                  <dt className="text-batu">Rentang estimasi</dt>
                  <dd>{d.jam} jam sejak VONA</dd>
                  <dt className="text-batu">Angin</dt>
                  <dd>
                    {d.angin.sumber} ({d.angin.lisensi}), lapisan {d.angin.lapisan_hpa.join('/')} hPa
                  </dd>
                </dl>
                <label htmlFor="abu-hours" className="mt-4">
                  Horizon estimasi
                </label>
                <select id="abu-hours" value={hours} onChange={(e) => setHours(Number(e.target.value))}>
                  {[3, 6, 9, 12].map((h) => (
                    <option key={h} value={h}>
                      {h} jam
                    </option>
                  ))}
                </select>
                {d.vona.deskripsi && <p className="teks-verbatim mt-4 text-sm">{d.vona.deskripsi}</p>}
                {d.peringatan.map((p) => (
                  <Notice key={p}>{p}</Notice>
                ))}
                <SainsSource attribution={env?.attribution} simulated={env?.simulated} extra={BASEMAP_SOURCES} />
              </Panel>
            </div>
          )}
          {d && (
            <Panel title="Kecamatan yang mungkin terkena abu" className="mt-5">
              {d.kecamatan.length ? (
                <TableBox label="Tabel kecamatan terdampak hujan abu">
                  <thead>
                    <tr>
                      <th scope="col">Kecamatan</th>
                      <th scope="col">Kabupaten</th>
                      <th scope="col">Kelas relatif</th>
                      <th scope="col">Perkiraan tiba</th>
                      <th scope="col">Jarak & arah</th>
                    </tr>
                  </thead>
                  <tbody>
                    {d.kecamatan.map((k) => (
                      <tr key={k.id}>
                        <td className="font-bold">{k.nama}</td>
                        <td>{k.kabupaten ?? '—'}</td>
                        <td>
                          <span className="inline-flex items-center gap-1.5">
                            <span className="inline-block size-3 rounded-sm" style={{ background: ABU_COLORS[k.kelas] }} aria-hidden="true" />
                            {ABU_LABEL[k.kelas]}
                          </span>
                        </td>
                        <td className="tabular">
                          {k.perkiraan_tiba_jam == null
                            ? '—'
                            : `±${num(k.perkiraan_tiba_jam)} jam${k.perkiraan_tiba_utc ? ` (${formatJam(k.perkiraan_tiba_utc)})` : ''}`}
                        </td>
                        <td className="tabular">
                          {num(k.jarak_km)} km, {k.arah_dari_gunung}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </TableBox>
              ) : (
                <p className="text-sm">Tidak ada kecamatan terdaftar di dalam jejak estimasi.</p>
              )}
              <ul className="mt-4 list-disc pl-5 text-xs leading-relaxed text-batu">
                {d.catatan.map((c) => (
                  <li key={c}>{c}</li>
                ))}
              </ul>
            </Panel>
          )}
        </DataState>
      </RoleGate>
    </SainsScreen>
  )
}

// ============================ Lahar ============================
const LAHAR_COLORS: Record<LaharLevel, string> = {
  pantau: '#8fb8c8',
  waspadai_lahar: '#0b7285',
  jauhi_sungai: '#4f2390',
}
const LAHAR_LINE: ExpressionSpecification = [
  'match',
  ['get', 'level'],
  'jauhi_sungai',
  LAHAR_COLORS.jauhi_sungai,
  'waspadai_lahar',
  LAHAR_COLORS.waspadai_lahar,
  LAHAR_COLORS.pantau,
]

function LaharChip({ level, label }: { level: LaharLevel; label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 font-semibold">
      <span className="inline-block h-1.5 w-4 rounded-full" style={{ background: LAHAR_COLORS[level] }} aria-hidden="true" />
      {label}
    </span>
  )
}

export function LaharPage() {
  const [volcano, setVolcano] = useState('MER')
  const [hours, setHours] = useState(6)
  const q = useData<LaharResult>(
    `/api/public/sains/lahar?volcano=${encodeURIComponent(volcano)}&hours=${hours}`,
    true,
    600_000,
  )
  const env = q.data as SainsEnvelope<LaharResult> | undefined
  const d = env?.data
  const summit = useMemo(
    () => (d ? { lng: d.volcano.lng, lat: d.volcano.lat, name: d.volcano.name ?? d.volcano.code } : null),
    [d],
  )
  return (
    <SainsScreen title="Pantauan lahar">
      <RoleGate roles={['bpbd', 'desa', 'pengamat']}>
        <EstimasiBanner label={d?.label ?? 'ESTIMASI — bukan informasi resmi PVMBG/BPPTKG'}>
          <p className="mt-1">Informasi lahar resmi dari BPPTKG dan BPBD setempat.</p>
        </EstimasiBanner>
        <div className="mb-5 grid gap-4 sm:grid-cols-2">
          <div>
            <VolcanoSelect id="lahar-volcano" value={volcano} onChange={setVolcano} />
          </div>
          <div>
            <label htmlFor="lahar-hours">Prakiraan hujan ke depan</label>
            <select id="lahar-hours" value={hours} onChange={(e) => setHours(Number(e.target.value))}>
              {[3, 6, 12, 24].map((h) => (
                <option key={h} value={h}>
                  {h} jam
                </option>
              ))}
            </select>
          </div>
        </div>
        <DataState pending={q.isPending} error={q.error}>
          {d && (
            <>
              <div className="split">
                <SainsMap
                  label="Peta pantauan lahar per alur sungai"
                  lines={d.rivers}
                  lineColor={LAHAR_LINE}
                  summit={summit}
                  legend={
                    <ul className="flex flex-wrap gap-x-3 gap-y-1">
                      {d.levels.map((l) => (
                        <li key={l.level}>
                          <LaharChip level={l.level} label={l.label} />
                        </li>
                      ))}
                    </ul>
                  }
                />
                <Panel title={`Ringkasan ${d.volcano.name ?? d.volcano.code}`}>
                  <div className="grid grid-cols-3 gap-3">
                    {d.levels.map((l) => (
                      <Metric key={l.level} label={l.label} value={d.summary[l.level] ?? 0} />
                    ))}
                  </div>
                  <p className="mt-2 text-xs text-batu">Jumlah alur sungai per tingkat pantauan (estimasi).</p>
                  <ul className="mt-4 space-y-2 text-sm">
                    {d.levels.map((l) => (
                      <li key={l.level}>
                        <LaharChip level={l.level} label={l.label} />: {l.advice}
                      </li>
                    ))}
                  </ul>
                  <Notice>{d.status_note}</Notice>
                  <p className="mt-4 text-xs leading-relaxed text-batu">
                    Ambang: {d.thresholds.hourly_mm} mm/jam, {d.thresholds.two_hour_mm} mm/2 jam, akumulasi{' '}
                    {d.thresholds.accumulated_mm} mm. {d.thresholds.note} Rujukan: {d.thresholds.source}
                  </p>
                  <SainsSource
                    attribution={env?.attribution}
                    simulated={env?.simulated}
                    extra={[
                      { source: 'Open-Meteo (open-meteo.com)', license: 'CC BY 4.0', url: 'https://open-meteo.com', used_for: 'prakiraan hujan per jam di hulu' },
                      { source: '© OpenStreetMap contributors', license: 'ODbL', url: 'https://www.openstreetmap.org/copyright', used_for: 'alur sungai' },
                      { source: 'MAGMA Indonesia, PVMBG', used_for: 'koordinat gunung api' },
                    ]}
                  />
                </Panel>
              </div>
              <Panel title="Alur sungai" className="mt-5">
                <TableBox label="Tabel pantauan lahar per sungai">
                  <thead>
                    <tr>
                      <th scope="col">Sungai</th>
                      <th scope="col">Tingkat pantauan</th>
                      <th scope="col">Maks mm/jam</th>
                      <th scope="col">Maks mm/2 jam</th>
                      <th scope="col">Akumulasi</th>
                      <th scope="col">Puncak</th>
                      <th scope="col">Kecamatan dekat</th>
                    </tr>
                  </thead>
                  <tbody>
                    {d.rivers.features.map((f) => {
                      const p = f.properties
                      return (
                        <tr key={String(p.id)}>
                          <td className="font-bold">{p.name}</td>
                          <td>
                            <LaharChip level={p.level} label={p.level_label} />
                          </td>
                          <td className="tabular">{num(p.max_intensity_mm_per_h)}</td>
                          <td className="tabular">{num(p.max_2h_mm)}</td>
                          <td className="tabular">{num(p.accumulated_mm)} mm</td>
                          <td className="tabular">{p.peak_at ? formatWaktu(p.peak_at) : '—'}</td>
                          <td>{p.districts.map((x) => x.name).join(', ') || '—'}</td>
                        </tr>
                      )
                    })}
                  </tbody>
                </TableBox>
              </Panel>
              {d.districts.length > 0 && (
                <Panel title="Kecamatan di dekat alur yang perlu diwaspadai" className="mt-5">
                  <ul className="space-y-2 text-sm">
                    {d.districts.map((k) => (
                      <li key={k.id} className="flex flex-wrap items-center gap-x-3">
                        <strong>{k.name}</strong>
                        <LaharChip level={k.level} label={k.level_label} />
                        <span className="text-batu">{k.rivers.join(', ')}</span>
                      </li>
                    ))}
                  </ul>
                </Panel>
              )}
            </>
          )}
        </DataState>
      </RoleGate>
    </SainsScreen>
  )
}

// ============================ Guncangan gempa ============================
type WhatIf = { lat: string; lng: string; mag: string; depth: string }

export function GuncanganPage() {
  const [form, setForm] = useState<WhatIf>({ lat: '-8.05', lng: '110.40', mag: '6.0', depth: '15' })
  const [amp, setAmp] = useState('0')
  const [scenario, setScenario] = useState<WhatIf | null>(null)
  const [formError, setFormError] = useState('')
  const path = scenario
    ? `/api/public/sains/guncangan?lat=${scenario.lat}&lng=${scenario.lng}&mag=${scenario.mag}&depth=${scenario.depth}&amplifikasi_mmi=${amp}`
    : `/api/public/sains/guncangan?eq=latest&amplifikasi_mmi=${amp}`
  const q = useData<GuncanganResult>(path, true, scenario ? 0 : 300_000)
  const env = q.data as SainsEnvelope<GuncanganResult> | undefined
  const d = env?.data

  function submit(e: FormEvent) {
    e.preventDefault()
    const [lat, lng, mag, depth] = [form.lat, form.lng, form.mag, form.depth].map(Number)
    if (![lat, lng, mag, depth].every(Number.isFinite)) return setFormError('Isi semua kolom dengan angka.')
    if (lat < -15 || lat > 10 || lng < 90 || lng > 145) return setFormError('Koordinat harus di wilayah Indonesia.')
    if (mag < 3 || mag > 9.5) return setFormError('Magnitudo 3,0 sampai 9,5.')
    if (depth < 0 || depth > 700) return setFormError('Kedalaman 0 sampai 700 km.')
    setFormError('')
    setScenario({ ...form })
  }

  const field = (key: keyof WhatIf, label: string, step: string) => (
    <div>
      <label htmlFor={`gc-${key}`}>{label}</label>
      <input
        id={`gc-${key}`}
        type="number"
        inputMode="decimal"
        step={step}
        required
        value={form[key]}
        onChange={(e) => setForm({ ...form, [key]: e.target.value })}
      />
    </div>
  )

  return (
    <SainsScreen title="Estimasi guncangan gempa">
      <RoleGate roles={['bpbd', 'desa', 'pengamat']}>
        <EstimasiBanner label={d?.label ?? 'ESTIMASI guncangan — bukan informasi resmi PVMBG/BMKG'} />
        <div className="split">
          <div>
            <DataState pending={q.isPending} error={q.error}>
              {d && (
                <SainsMap
                  label="Peta estimasi intensitas guncangan per kecamatan"
                  points={d.geojson}
                  legend={
                    <>
                      <p className="mb-1 font-bold">Perkiraan MMI</p>
                      <ul className="flex flex-wrap gap-x-2 gap-y-1">
                        {[3, 4, 5, 6, 7, 8].map((m) => (
                          <li key={m} className="flex items-center gap-1">
                            <span className="inline-block size-3 rounded-full border border-basal/30" style={{ background: MMI_COLORS[m - 1] }} aria-hidden="true" />
                            {['III', 'IV', 'V', 'VI', 'VII', 'VIII'][m - 3]}
                          </li>
                        ))}
                        <li className="flex items-center gap-1">
                          <span className="inline-block size-3 rounded-full bg-sim" aria-hidden="true" />
                          Episenter
                        </li>
                      </ul>
                    </>
                  }
                />
              )}
            </DataState>
          </div>
          <Panel title={scenario ? 'Skenario what-if' : 'Gempa terbaru dari MAGMA'}>
            {d && (
              <dl className="mb-4 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
                <dt className="text-batu">Magnitudo</dt>
                <dd className="tabular">M {num(d.gempa.magnitudo)}</dd>
                <dt className="text-batu">Kedalaman</dt>
                <dd className="tabular">{num(d.gempa.kedalaman_km)} km</dd>
                <dt className="text-batu">Lokasi</dt>
                <dd>{d.gempa.lokasi ?? `${d.gempa.lat}, ${d.gempa.lng}`}</dd>
                {d.gempa.waktu && (
                  <>
                    <dt className="text-batu">Waktu</dt>
                    <dd>{formatWaktu(d.gempa.waktu)}</dd>
                  </>
                )}
              </dl>
            )}
            <form onSubmit={submit} aria-describedby="gc-help" noValidate>
              <p id="gc-help" className="mb-3 text-sm text-batu">
                Hitung skenario sendiri (bukan laporan MAGMA). Nilai hanya untuk latihan perencanaan.
              </p>
              <div className="grid grid-cols-2 gap-3">
                {field('lat', 'Lintang (−15 s.d. 10)', '0.01')}
                {field('lng', 'Bujur (90 s.d. 145)', '0.01')}
                {field('mag', 'Magnitudo', '0.1')}
                {field('depth', 'Kedalaman (km)', '1')}
              </div>
              <label htmlFor="gc-amp" className="mt-3">
                Asumsi amplifikasi tapak (MMI)
              </label>
              <select id="gc-amp" value={amp} onChange={(e) => setAmp(e.target.value)}>
                {['0', '0.5', '1', '1.5', '2'].map((a) => (
                  <option key={a} value={a}>
                    +{a.replace('.', ',')}
                  </option>
                ))}
              </select>
              {formError && (
                <p role="alert" className="mt-3 text-sm font-semibold text-sim">
                  {formError}
                </p>
              )}
              <div className="mt-4 flex flex-wrap gap-2">
                <button type="submit" className="btn">
                  <Calculator aria-hidden="true" />
                  Hitung skenario
                </button>
                {scenario && (
                  <button type="button" className="btn-secondary" onClick={() => setScenario(null)}>
                    <RefreshCw aria-hidden="true" />
                    Kembali ke gempa terbaru
                  </button>
                )}
              </div>
            </form>
            {d?.catatan.map((c) => (
              <Notice key={c}>{c}</Notice>
            ))}
            {d && (
              <p className="mt-4 text-xs text-batu">
                Metode: {d.metode.model}
                {d.metode.jurnal ? `, ${d.metode.jurnal}` : ''}.
              </p>
            )}
            <SainsSource attribution={env?.attribution} simulated={env?.simulated} extra={BASEMAP_SOURCES} />
          </Panel>
        </div>
        {d && (
          <Panel title="Perkiraan intensitas per kecamatan" className="mt-5">
            <TableBox label="Tabel perkiraan intensitas guncangan per kecamatan">
              <thead>
                <tr>
                  <th scope="col">Kecamatan</th>
                  <th scope="col">MMI</th>
                  <th scope="col">Nilai ± sigma</th>
                  <th scope="col">Gambaran</th>
                  <th scope="col">Jarak hiposenter</th>
                </tr>
              </thead>
              <tbody>
                {d.kecamatan.map((k) => (
                  <tr key={k.region_id}>
                    <td className="font-bold">{k.nama}</td>
                    <td>
                      <span className="inline-flex items-center gap-1.5 font-bold">
                        <span className="inline-block size-3 rounded-full border border-basal/30" style={{ background: MMI_COLORS[k.mmi - 1] }} aria-hidden="true" />
                        {k.mmi_romawi}
                      </span>
                    </td>
                    <td className="tabular">
                      {num(k.mmi_nilai, 2)} ± {num(k.mmi_sigma, 2)}
                    </td>
                    <td>
                      {k.deskripsi}
                      {k.di_luar_rentang_valid && <span className="ml-1 text-xs text-batu">(di luar rentang valid)</span>}
                    </td>
                    <td className="tabular">{num(k.jarak_hiposenter_km)} km</td>
                  </tr>
                ))}
              </tbody>
            </TableBox>
          </Panel>
        )}
      </RoleGate>
    </SainsScreen>
  )
}

// ============================ Rantai bahaya (Bayes) ============================
const STATE_LABEL: Record<string, string> = {
  tidak: 'Tidak',
  ya: 'Ya',
  tipis: 'Tipis',
  tebal: 'Tebal',
  rendah: 'Rendah',
  sedang: 'Sedang',
  tinggi: 'Tinggi',
}
const OBSERVABLE: { node: string; label: string; states: string[] }[] = [
  { node: 'hujan_abu', label: 'Hujan abu di permukiman', states: ['tidak', 'tipis', 'tebal'] },
  { node: 'lahar', label: 'Lahar teramati di alur sungai', states: ['tidak', 'ya'] },
  { node: 'jalan_putus', label: 'Jalan/jembatan jalur evakuasi putus', states: ['tidak', 'ya'] },
  { node: 'pengungsian_penuh', label: 'Pengungsian kelebihan kapasitas', states: ['tidak', 'ya'] },
]
const HUJAN = [
  ['', 'Tidak diisi (pakai prior musim)'],
  ['tidak_hujan', 'Tidak hujan'],
  ['ringan', 'Ringan'],
  ['sedang', 'Sedang'],
  ['lebat', 'Lebat'],
  ['sangat_lebat', 'Sangat lebat'],
]

function Bar({ value, base, label }: { value: number; base?: number; label: string }) {
  return (
    <div>
      <div className="flex justify-between text-[13px]">
        <span>{label}</span>
        <strong className="tabular">{pct(value)}</strong>
      </div>
      <div
        className="mt-1 h-2.5 overflow-hidden rounded-full bg-navy-50"
        role="img"
        aria-label={`${label} ${pct(value)}${base != null ? `, hanya status resmi ${pct(base)}` : ''}`}
      >
        <div className="h-full rounded-full bg-teal" style={{ width: `${Math.min(100, value * 100)}%` }} />
      </div>
      {base != null && (
        <div className="mt-0.5 h-1 overflow-hidden rounded-full bg-navy-50" aria-hidden="true">
          <div className="h-full rounded-full bg-navy-300" style={{ width: `${Math.min(100, base * 100)}%` }} />
        </div>
      )}
    </div>
  )
}

export function RantaiPage() {
  const [volcano, setVolcano] = useState('MER')
  const [hujan, setHujan] = useState('')
  const [okupansi, setOkupansi] = useState('')
  const [bukti, setBukti] = useState<Record<string, string>>({})
  const run = useMutation({
    mutationFn: (body: unknown) => api.post<SainsEnvelope<RantaiResult>>('/api/ops/sains/rantai', body),
  })
  const d = run.data?.data

  function submit(e: FormEvent) {
    e.preventDefault()
    const ok = okupansi.trim() === '' ? null : Number(okupansi)
    run.mutate({
      volcano_code: volcano,
      prakiraan_hujan: hujan || null,
      okupansi_pct: ok != null && Number.isFinite(ok) ? ok : null,
      bukti_tambahan: Object.fromEntries(Object.entries(bukti).filter(([, v]) => v)),
    })
  }

  return (
    <SainsScreen title="Rantai bahaya">
      <RoleGate roles={['bpbd']}>
        <EstimasiBanner label={d?.label ?? 'ESTIMASI risiko berantai — bukan informasi resmi PVMBG/BPBD; CPT adalah asumsi yang perlu kalibrasi BPBD'} />
        <div className="split">
          <Panel title="Bukti yang diketahui">
            <form onSubmit={submit}>
              <VolcanoSelect id="rantai-volcano" value={volcano} onChange={setVolcano} />
              <p className="mt-2 text-xs text-batu">
                Tingkat aktivitas gunung hanya diambil dari status resmi MAGMA sebagai bukti, tidak diisi atau
                diprediksi di sini.
              </p>
              <label htmlFor="rantai-hujan" className="mt-4">
                Prakiraan hujan di lereng
              </label>
              <select id="rantai-hujan" value={hujan} onChange={(e) => setHujan(e.target.value)}>
                {HUJAN.map(([v, l]) => (
                  <option key={v} value={v}>
                    {l}
                  </option>
                ))}
              </select>
              <label htmlFor="rantai-okupansi" className="mt-4">
                Okupansi pengungsian (%)
              </label>
              <input
                id="rantai-okupansi"
                type="number"
                inputMode="decimal"
                min={0}
                max={1000}
                placeholder="Kosongkan untuk memakai data pengungsian aplikasi"
                value={okupansi}
                onChange={(e) => setOkupansi(e.target.value)}
              />
              <fieldset className="mt-4">
                <legend className="mb-2 text-xs font-bold text-batu">Pengamatan lapangan (opsional)</legend>
                <div className="grid gap-3 sm:grid-cols-2">
                  {OBSERVABLE.map((o) => (
                    <div key={o.node}>
                      <label htmlFor={`rantai-${o.node}`}>{o.label}</label>
                      <select
                        id={`rantai-${o.node}`}
                        value={bukti[o.node] ?? ''}
                        onChange={(e) => setBukti({ ...bukti, [o.node]: e.target.value })}
                      >
                        <option value="">Belum diamati</option>
                        {o.states.map((s) => (
                          <option key={s} value={s}>
                            {STATE_LABEL[s] ?? s}
                          </option>
                        ))}
                      </select>
                    </div>
                  ))}
                </div>
              </fieldset>
              <button type="submit" className="btn mt-5 w-full" disabled={run.isPending}>
                <Calculator aria-hidden="true" />
                {run.isPending ? 'Menghitung…' : 'Hitung peluang berantai'}
              </button>
            </form>
            {run.error && <Notice>{run.error.message}</Notice>}
          </Panel>
          <Panel title="Titik paling mungkin gagal">
            {!d && <p className="text-sm text-batu">Isi bukti lalu tekan Hitung.</p>}
            {d && (
              <>
                <div className="mb-4 rounded-2xl bg-navy-50 p-3 text-sm">
                  <p className="text-xs text-batu">Bukti status resmi (verbatim dari MAGMA, bukan prediksi)</p>
                  <p className="font-bold">
                    {d.bukti_resmi.nama} · {d.bukti_resmi.status_text ?? 'status belum tersedia'}
                  </p>
                  <p className="text-xs text-batu">{d.bukti_resmi.sumber}</p>
                  {d.okupansi_pct_dipakai != null && (
                    <p className="mt-1 text-xs">
                      Okupansi dipakai: {num(d.okupansi_pct_dipakai)}%
                      {d.okupansi_aplikasi ? ` (data ${d.okupansi_aplikasi.jumlah_pengungsian} pengungsian aplikasi)` : ' (isian operator)'}
                    </p>
                  )}
                </div>
                <ol className="space-y-3" aria-label="Peringkat titik gagal">
                  {d.titik_paling_mungkin_gagal.map((r) => (
                    <li key={r.simpul}>
                      <Bar
                        value={r.peluang}
                        base={d.posterior[r.simpul]?.hanya_level_resmi[r.keadaan_gagal]}
                        label={`${r.peringkat}. ${r.label} (${STATE_LABEL[r.keadaan_gagal] ?? r.keadaan_gagal})`}
                      />
                    </li>
                  ))}
                </ol>
                <p className="mt-3 flex items-center gap-3 text-xs text-batu">
                  <span className="inline-flex items-center gap-1">
                    <span className="inline-block h-2 w-4 rounded-full bg-teal" aria-hidden="true" /> dengan semua bukti
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <span className="inline-block h-1 w-4 rounded-full bg-navy-300" aria-hidden="true" /> hanya status resmi
                  </span>
                </p>
              </>
            )}
            <SainsSource attribution={run.data?.attribution} simulated={run.data?.simulated} />
          </Panel>
        </div>
        {d && (
          <Panel title="Peluang tiap simpul" className="mt-5">
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {Object.entries(d.posterior).map(([node, p]) => (
                <section key={node} aria-label={p.label}>
                  <h3 className="mb-2 text-sm font-bold">{p.label}</h3>
                  <div className="space-y-2">
                    {Object.entries(p.peluang).map(([s, v]) => (
                      <Bar key={s} value={v} base={p.hanya_level_resmi[s]} label={STATE_LABEL[s] ?? s} />
                    ))}
                  </div>
                </section>
              ))}
            </div>
            <p className="mt-4 text-xs text-batu">
              Metode: {d.metode}. Semua tabel peluang bersyarat (CPT) adalah asumsi tim dan wajib dikalibrasi BPBD.
            </p>
          </Panel>
        )}
      </RoleGate>
    </SainsScreen>
  )
}

// ============================ Helicorder ============================
function HourBars({ data }: { data: HeliResult['per_jam'] }) {
  const max = Math.max(1, ...data.map((d) => d.jumlah))
  const w = 28
  const h = 140
  const gap = 6
  const width = data.length * (w + gap)
  return (
    <figure>
      <svg
        viewBox={`0 0 ${width} ${h + 22}`}
        className="h-auto w-full max-w-full"
        role="img"
        aria-label={`Jumlah sinyal per jam: ${data.map((d) => `jam ke-${d.jam_ke + 1} ${d.jumlah}`).join(', ')}`}
      >
        {data.map((d, i) => {
          const bh = (d.jumlah / max) * (h - 16)
          const x = i * (w + gap)
          return (
            <g key={d.jam_ke}>
              <rect x={x} y={h - bh} width={w} height={bh} rx={4} fill="var(--color-teal)" />
              <text x={x + w / 2} y={h - bh - 4} textAnchor="middle" fontSize="11" fill="var(--color-basal)">
                {d.jumlah}
              </text>
              <text x={x + w / 2} y={h + 16} textAnchor="middle" fontSize="11" fill="var(--color-batu)">
                {d.jam_ke + 1}
              </text>
            </g>
          )
        })}
      </svg>
      <figcaption className="mt-1 text-xs text-batu">Jam ke- sejak awal gambar (baris teratas)</figcaption>
    </figure>
  )
}

export function HelicorderPage() {
  const [volcano, setVolcano] = useState('MER')
  const [fetchOn, setFetchOn] = useState(false)
  const [menit, setMenit] = useState('30')
  const [file, setFile] = useState<File | null>(null)
  const [fileError, setFileError] = useState('')
  const [showAll, setShowAll] = useState(false)
  const latest = useData<HeliResult>(
    `/api/ops/sains/helicorder?volcano=${encodeURIComponent(volcano)}&menit_per_baris=${Number(menit) || 30}`,
    fetchOn,
    0,
  )
  const upload = useMutation({ mutationFn: (f: File) => analyzeHelicorder(f, Number(menit) || 30) })
  const [source, setSource] = useState<'magma' | 'unggah'>('magma')
  const env = (source === 'unggah' ? upload.data : latest.data) as SainsEnvelope<HeliResult> | undefined
  const d = env?.data

  function pick(f: File | null) {
    setFile(f)
    if (!f) return setFileError('')
    if (!HELI_TYPES.includes(f.type)) return setFileError('Gambar harus PNG, JPEG, atau GIF.')
    if (f.size > HELI_MAX_BYTES) return setFileError('Ukuran gambar maksimal 5 MB.')
    setFileError('')
  }

  const rows = d ? (showAll ? d.sinyal : d.sinyal.slice(0, 40)) : []
  return (
    <SainsScreen title="Pembaca helicorder">
      <RoleGate roles={['bpbd', 'pengamat']}>
        <div
          role="note"
          className="mb-5 rounded-2xl border-2 border-dashed border-yellow-500 bg-yellow-50 px-4 py-3 text-[14px] font-semibold text-yellow-950"
        >
          <p className="font-extrabold tracking-wide">HEURISTIK OTOMATIS</p>
          <p>{d?.label ?? 'Jumlah sinyal terdeteksi otomatis dari gambar helicorder — bukan klasifikasi gempa resmi PVMBG'}</p>
          <p className="mt-1 font-normal">
            Tidak menyatakan tingkat aktivitas gunung api. Status resmi hanya dari MAGMA Indonesia (PVMBG).
          </p>
        </div>
        <div className="split">
          <Panel title="Sumber gambar">
            <VolcanoSelect id="heli-volcano" value={volcano} onChange={setVolcano} />
            <label htmlFor="heli-menit" className="mt-4">
              Menit per baris jejak
            </label>
            <input
              id="heli-menit"
              type="number"
              min={1}
              max={240}
              inputMode="numeric"
              value={menit}
              onChange={(e) => setMenit(e.target.value)}
            />
            <button
              type="button"
              className="btn mt-4 w-full"
              onClick={() => {
                setSource('magma')
                if (fetchOn) void latest.refetch()
                else setFetchOn(true)
              }}
              disabled={latest.isFetching}
            >
              <RefreshCw aria-hidden="true" />
              {latest.isFetching ? 'Mengambil…' : 'Ambil helicorder terbaru dari MAGMA'}
            </button>
            {latest.error && source === 'magma' && <Notice>{latest.error.message}</Notice>}
            <form
              className="mt-6 border-t border-garis pt-5"
              onSubmit={(e) => {
                e.preventDefault()
                if (!file || fileError) return
                setSource('unggah')
                upload.mutate(file)
              }}
            >
              <label htmlFor="heli-file">Atau unggah gambar helicorder (PNG/JPEG/GIF, maks 5 MB)</label>
              <input
                id="heli-file"
                type="file"
                accept={HELI_TYPES.join(',')}
                aria-describedby={fileError ? 'heli-file-error' : undefined}
                onChange={(e) => pick(e.target.files?.[0] ?? null)}
              />
              {fileError && (
                <p id="heli-file-error" role="alert" className="mt-2 text-sm font-semibold text-sim">
                  {fileError}
                </p>
              )}
              <button type="submit" className="btn-secondary mt-3 w-full" disabled={!file || Boolean(fileError) || upload.isPending}>
                <Upload aria-hidden="true" />
                {upload.isPending ? 'Menganalisis…' : 'Analisis gambar'}
              </button>
              {upload.error && source === 'unggah' && <Notice>{upload.error.message}</Notice>}
            </form>
          </Panel>
          <Panel title="Sinyal per jam">
            {!d && <p className="text-sm text-batu">Ambil helicorder MAGMA atau unggah gambar untuk mulai.</p>}
            {d && (
              <>
                <div className="mb-4 grid grid-cols-2 gap-3">
                  <Metric label="Sinyal terdeteksi" value={d.jumlah_sinyal} />
                  <Metric label="Durasi gambar" value={`${num(d.meta.durasi_gambar_menit / 60)} jam`} />
                </div>
                <HourBars data={d.per_jam} />
                <p className="mt-3 flex items-center gap-2 text-xs text-batu">
                  <FileImage className="size-4" aria-hidden="true" />
                  {d.sumber?.unggahan
                    ? `Unggahan: ${d.sumber.nama_berkas ?? ''}`
                    : `MAGMA ${d.sumber?.scnl ?? volcano}${d.sumber?.waktu_sumber ? `, ${formatWaktu(d.sumber.waktu_sumber)}` : ''}`}
                </p>
              </>
            )}
            {source === 'magma' ? (
              <SainsSource attribution={env?.attribution} simulated={env?.simulated} />
            ) : (
              <p className="mt-5 border-t border-garis pt-3 text-[12.5px] text-batu">
                Sumber: gambar unggahan operator (analisis Gethok Tular). Gethok Tular bukan kanal peringatan resmi PVMBG.
              </p>
            )}
          </Panel>
        </div>
        {d && (
          <Panel title="Daftar sinyal" className="mt-5">
            <TableBox label="Tabel sinyal terdeteksi">
              <thead>
                <tr>
                  <th scope="col">#</th>
                  <th scope="col">Mulai (menit ke-)</th>
                  <th scope="col">Durasi</th>
                  <th scope="col">Baris</th>
                  <th scope="col">Amplitudo relatif</th>
                  <th scope="col">Kelas durasi (heuristik)</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((s, i) => (
                  <tr key={`${s.mulai_menit}-${i}`}>
                    <td className="tabular">{i + 1}</td>
                    <td className="tabular">{num(s.mulai_menit)}</td>
                    <td className="tabular">{num(s.durasi_detik)} dtk</td>
                    <td className="tabular">{s.baris + 1}</td>
                    <td className="tabular">{pct(s.amplitudo_relatif)}</td>
                    <td>{s.kelas_durasi_heuristik === 'pendek' ? 'Pendek' : 'Panjang'}</td>
                  </tr>
                ))}
              </tbody>
            </TableBox>
            {d.sinyal.length > 40 && (
              <button type="button" className="btn-secondary mt-4" onClick={() => setShowAll((v) => !v)}>
                {showAll ? 'Tampilkan 40 pertama' : `Tampilkan semua (${d.sinyal.length})`}
              </button>
            )}
            <ul className="mt-4 list-disc pl-5 text-xs leading-relaxed text-batu">
              {d.catatan.map((c) => (
                <li key={c}>{c}</li>
              ))}
            </ul>
          </Panel>
        )}
      </RoleGate>
    </SainsScreen>
  )
}

// ============================ Radar SAR ============================
const SAR_COLOR: ExpressionSpecification = ['match', ['get', 'arah'], 'naik', '#7a4524', '#0b7285']

export function SarPage() {
  const [volcano, setVolcano] = useState('MER')
  const q = useData<SarResult>(`/api/ops/sains/sar?volcano=${encodeURIComponent(volcano)}`, true, 0)
  const env = q.data as SainsEnvelope<SarResult> | undefined
  const d = env?.data
  const summit = useMemo(
    () => (d?.gunung.lat != null && d.gunung.lng != null ? { lat: d.gunung.lat, lng: d.gunung.lng, name: d.gunung.nama ?? d.gunung.kode } : null),
    [d],
  )
  const after = d?.sumber_data.adegan_sesudah?.map((a) => a.datetime).filter(Boolean).sort().at(-1)
  return (
    <SainsScreen title="Perubahan permukaan (radar)">
      <RoleGate roles={['bpbd', 'pengamat']}>
        <EstimasiBanner label={d?.label ?? 'ESTIMASI perubahan permukaan dari citra radar — perlu verifikasi lapangan, bukan informasi resmi PVMBG'} />
        <div className="mb-5 max-w-sm">
          <VolcanoSelect id="sar-volcano" value={volcano} onChange={setVolcano} />
        </div>
        <DataState pending={q.isPending} error={q.error}>
          {d && (
            <>
              <div className="split">
                <SainsMap
                  label="Peta area perubahan permukaan dari radar Sentinel-1"
                  polygons={d.perubahan}
                  polygonColor={SAR_COLOR}
                  summit={summit}
                  legend={
                    <>
                      <ul className="flex flex-wrap gap-x-3 gap-y-1">
                        <li className="flex items-center gap-1.5">
                          <span className="inline-block size-3 rounded-sm bg-jati" aria-hidden="true" /> Hamburan naik
                        </li>
                        <li className="flex items-center gap-1.5">
                          <span className="inline-block size-3 rounded-sm bg-teal" aria-hidden="true" /> Hamburan turun
                        </li>
                      </ul>
                      <p className="mt-1">{env?.attribution?.copernicus ?? 'Contains modified Copernicus Sentinel data'}</p>
                    </>
                  }
                />
                <Panel title={`${d.gunung.nama ?? d.gunung.kode} · kejadian ${d.tanggal_kejadian}`}>
                  <div className="grid grid-cols-2 gap-3">
                    <Metric label="Total luas berubah" value={`${num(d.total_luas_berubah_km2, 2)} km²`} />
                    <Metric label="Area terdeteksi" value={d.perubahan.features.length} />
                  </div>
                  <dl className="mt-4 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
                    <dt className="text-batu">Adegan sesudah terakhir</dt>
                    <dd>{after ? formatWaktu(after) : '—'}</dd>
                    <dt className="text-batu">Orbit</dt>
                    <dd>
                      {d.sumber_data.arah_orbit ?? '—'}
                      {d.sumber_data.orbit_relatif ? `, relatif ${d.sumber_data.orbit_relatif}` : ''}
                    </dd>
                    <dt className="text-batu">Diproses</dt>
                    <dd>{formatWaktu(d.dibuat_pada)}</dd>
                  </dl>
                  {d.sintetis && <Notice>Hasil ini dari data sintetis untuk uji, bukan citra asli.</Notice>}
                  <SainsSource attribution={env?.attribution} simulated={env?.simulated} extra={BASEMAP_SOURCES.slice(0, 1)} />
                  <p className="mt-2 text-[12.5px] font-semibold text-batu">
                    {env?.attribution?.copernicus ?? 'Contains modified Copernicus Sentinel data'}
                  </p>
                </Panel>
              </div>
              <Panel title="Ringkasan per kecamatan (cakupan akun Anda)" className="mt-5">
                {d.ringkasan_kecamatan.length ? (
                  <TableBox label="Tabel luas perubahan per kecamatan">
                    <thead>
                      <tr>
                        <th scope="col">Kecamatan</th>
                        <th scope="col">Kabupaten</th>
                        <th scope="col">Luas berubah</th>
                        <th scope="col">Jarak titik kecamatan ke perubahan</th>
                      </tr>
                    </thead>
                    <tbody>
                      {d.ringkasan_kecamatan.map((k) => (
                        <tr key={k.id}>
                          <td className="font-bold">{k.nama}</td>
                          <td>{k.kabupaten ?? '—'}</td>
                          <td className="tabular">{num(k.luas_berubah_km2, 2)} km²</td>
                          <td className="tabular">{num(k.jarak_titik_ke_perubahan_km)} km</td>
                        </tr>
                      ))}
                    </tbody>
                  </TableBox>
                ) : (
                  <p className="text-sm">Tidak ada perubahan di kecamatan dalam cakupan akun Anda.</p>
                )}
                {d.luas_di_luar_kecamatan_terdaftar_km2 > 0 && (
                  <p className="mt-3 text-xs text-batu">
                    {num(d.luas_di_luar_kecamatan_terdaftar_km2, 2)} km² berada di luar kecamatan terdaftar.
                  </p>
                )}
                <ul className="mt-4 list-disc pl-5 text-xs leading-relaxed text-batu">
                  {d.catatan.map((c) => (
                    <li key={c}>{c}</li>
                  ))}
                </ul>
              </Panel>
            </>
          )}
        </DataState>
      </RoleGate>
    </SainsScreen>
  )
}
