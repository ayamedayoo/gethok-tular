import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import {
  Accessibility,
  Battery,
  Boxes,
  Check,
  CheckCheck,
  Clipboard,
  Download,
  Droplets,
  Radio,
  RouteOff,
  Truck,
  Users,
  Wifi,
  WifiOff,
  Square,
  Volume2,
} from 'lucide-react'
import { useData, usePost, usePostTo } from '../../api/operations'
import {
  DataSource,
  DataState,
  Metric,
  Notice,
  Panel,
  Screen,
} from '../../components/Workspace'
import { useAuth } from '../../auth/context'
import type { AlertSummary, MeshReport, Region } from '../../api/types'
import { formatRelatif } from '../../lib/time'
import { API_MODE } from '../../api/config'
import { api } from '../../api/client'

type Node = {
  id: string
  name: string
  online: boolean
  battery: number | null
  ack: boolean
  region_id?: string
}
export function KentonganPage() {
  const [params] = useSearchParams()
  const q = useData<Node[]>('/api/ops/mesh/nodes')
  const action = usePost<{ targets?: { ok: boolean }[] }>('/api/ops/announce')
  const [message, setMessage] = useState('')
  const [selection, setSelection] = useState(params.get('alert_id') ?? '')
  const [selectedRegion, setRegion] = useState('')
  const regions = useData<Region[]>('/api/public/regions/demo', API_MODE === 'live')
  const alerts = useData<AlertSummary[]>('/api/public/alerts?limit=50')
  const alert = alerts.data?.data.find((a) => a.id === selection) ?? alerts.data?.data[0]
  const preview = useData<{ text: string; regions: string[] }>(
    `/api/ops/announce/preview?alert_id=${encodeURIComponent(alert?.id ?? '')}`, Boolean(alert),
  )
  const targets = preview.data?.data.regions ?? []
  const region = targets.find((id) => id === selectedRegion) ??
    targets.find((id) => regions.data?.data.find((r) => r.id === id)?.name.toLowerCase() === 'cangkringan') ?? targets[0]
  const announcement = useData<{ text: string }>(
    `/api/ops/announcement-script?alert_id=${encodeURIComponent(alert?.id ?? '')}&region_id=${region ?? ''}`,
    Boolean(alert && region),
  )
  const nodes = q.data?.data ?? []
  const script = announcement.data?.data.text ?? ''
  return (
    <Screen
      title="Kentongan desa"
      subtitle="Periksa pesan dan tujuan sebelum mengirim"
    >
      <div className="split">
        <Panel>
          <div className="network-summary">
            <Radio aria-hidden="true" />
            <div>
              <p>Kentongan online</p>
              <strong>
                {nodes.filter((n) => n.online).length}
                <span> / {nodes.length}</span>
              </strong>
            </div>
            <span className="network-example">{API_MODE === 'mock' ? 'Jaringan contoh' : 'Status gateway'}</span>
          </div>
          <DataState pending={q.isPending} error={q.error}>
            <div className="node-list">
              {nodes.map((n) => (
                <article className="node-card" key={n.id}>
                  <span
                    className={`node-symbol ${n.online ? '' : 'node-offline'}`}
                  >
                    {n.online ? (
                      <Wifi aria-hidden="true" />
                    ) : (
                      <WifiOff aria-hidden="true" />
                    )}
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-3">
                      <strong>{n.name}</strong>
                      <span className="text-xs font-semibold text-batu">
                        {n.online ? 'Online' : 'Offline'}
                      </span>
                    </div>
                    <div className="node-battery">
                      <Battery aria-hidden="true" />
                      <span>
                        <i
                          style={{
                            width: `${Math.max(0, Math.min(100, n.battery ?? 0))}%`,
                          }}
                        />
                      </span>
                      <b>{n.battery == null ? '—' : n.battery + '%'}</b>
                    </div>
                    <p className="node-ack">
                      {n.ack ? (
                        <CheckCheck aria-hidden="true" />
                      ) : (
                        <Radio aria-hidden="true" />
                      )}
                      {n.ack ? 'ACK diterima' : 'Belum ada ACK'}
                    </p>
                  </div>
                </article>
              ))}
            </div>
            <label htmlFor="announce-alert" className="mt-5">Kabar yang diteruskan</label>
            <select id="announce-alert" value={alert?.id ?? ''} onChange={(e) => setSelection(e.target.value)}>
              {!alert && <option value="">Belum ada kabar</option>}
              {alerts.data?.data.map((a) => <option value={a.id} key={a.id}>{a.title}</option>)}
            </select>
            <label htmlFor="announce-region" className="mt-4">Wilayah tujuan</label>
            <select id="announce-region" value={region ?? ''} onChange={(e) => setRegion(e.target.value)} disabled={!targets.length}>
              {!targets.length && <option value="">{preview.isPending ? 'Memuat wilayah…' : 'Belum ada wilayah tujuan'}</option>}
              {targets.map((id) => <option key={id} value={id}>
                {regions.data?.data.find((r) => r.id === id)?.name ?? (API_MODE === 'mock' ? 'Cangkringan' : id)}
              </option>)}
            </select>
            {preview.data && <p className="teks-verbatim mt-3 text-sm">{preview.data.data.text}</p>}
            {alerts.data && (
              <DataSource attribution={alerts.data.attribution} simulated={alerts.data.simulated} />
            )}
            {preview.error && <Notice>{preview.error.message}</Notice>}
            <button
              className="btn mt-5 w-full"
              disabled={action.isPending || !region || !alert || !nodes.length}
              onClick={() => {
                if (
                  window.confirm(
                    `${preview.data?.data.text ?? ''}\n\nKonfirmasi kirim ke wilayah ${regions.data?.data.find((r) => r.id === region)?.name ?? region}?`,
                  )
                )
                  action.mutate({
                    confirm: true,
                    alert_id: alert?.id,
                    node_group: region,
                  })
              }}
            >
              <Radio aria-hidden="true" />
              Umumkan ke kentongan
            </button>
            {action.error && <Notice>{action.error.message}</Notice>}
            {!nodes.length && !q.isPending && !q.error && <Notice>
              Belum ada node terdaftar. Sambungkan gateway dan daftarkan node sebelum mengirim pengumuman.
            </Notice>}
            {action.isSuccess && <Notice>
              {action.data.data.targets
                ? `${action.data.data.targets.filter((t) => t.ok).length}/${action.data.data.targets.length} tujuan diterima gateway. Periksa ACK node untuk memastikan pesan diterima perangkat.`
                : 'Pengumuman contoh tercatat. ACK pada mode ini merupakan data latihan.'}
            </Notice>}
          </DataState>
        </Panel>
        <div className="grid gap-[22px]">
        <Panel title="Naskah pengumuman">
          <span className="pill mb-4">{API_MODE === 'mock' ? 'Skenario latihan' : 'Teks dari server'}</span>
          <div className="announcement-script">
            <Radio aria-hidden="true" />
            <p className="teks-verbatim text-sm leading-[1.8]">{script || 'Pilih kabar dengan wilayah tujuan untuk memuat naskah.'}</p>
          </div>
          <button
            className="btn-secondary mt-5"
            disabled={!script}
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(script)
                setMessage('Naskah disalin.')
              } catch {
                setMessage('Pilih teks naskah untuk menyalinnya.')
              }
            }}
          >
            <Clipboard aria-hidden="true" />
            Salin naskah
          </button>
          {alert && region && script && (
            <SpeakScript key={`${alert.id}-${region}`} alertId={alert.id} regionId={region} script={script} />
          )}
          <p role="status" className="mt-3 text-sm">
            {message}
          </p>
        </Panel>
        <NodeReports />
        </div>
      </div>
    </Screen>
  )
}

/**
 * Pengumuman suara: di server, naskah yang sama dibacakan mesin TTS menjadi WAV.
 * Mode contoh memakai suara bawaan peramban dan menyebutnya begitu.
 */
function SpeakScript({ alertId, regionId, script }: { alertId: string; regionId: string; script: string }) {
  const [src, setSrc] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [speaking, setSpeaking] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => () => {
    if (src) URL.revokeObjectURL(src)
  }, [src])
  useEffect(() => () => window.speechSynthesis?.cancel(), [])
  const browserVoice = API_MODE === 'mock'
  const play = async () => {
    setError('')
    if (browserVoice) {
      const synth = window.speechSynthesis
      if (!synth) return setError('Peramban ini tidak bisa membacakan teks. Bacakan naskah secara langsung.')
      if (speaking) {
        synth.cancel()
        return setSpeaking(false)
      }
      const u = new SpeechSynthesisUtterance(script.replace('[SIMULASI]', 'Simulasi.'))
      u.lang = 'id-ID'
      u.rate = 0.92
      u.onend = () => setSpeaking(false)
      u.onerror = () => setSpeaking(false)
      setSpeaking(true)
      synth.speak(u)
      return
    }
    setBusy(true)
    try {
      setSrc(await api.audio(
        `/api/ops/announcement-audio?alert_id=${encodeURIComponent(alertId)}&region_id=${encodeURIComponent(regionId)}`,
      ))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Pengumuman suara belum tersedia.')
    } finally {
      setBusy(false)
    }
  }
  return (
    <div className="speak-script">
      {src ? (
        <audio controls autoPlay src={src} className="w-full">
          Peramban tidak mendukung pemutar audio.
        </audio>
      ) : (
        <button type="button" className="btn-secondary" onClick={play} disabled={busy}>
          {speaking ? <Square aria-hidden="true" /> : <Volume2 aria-hidden="true" />}
          {busy ? 'Menyiapkan suara…' : speaking ? 'Hentikan' : 'Putar pengumuman'}
        </button>
      )}
      <p className="calc-label mt-2">
        {browserVoice
          ? 'Mode contoh: dibacakan suara bawaan peramban. Di server, naskah yang sama dibacakan mesin TTS menjadi berkas WAV untuk pengeras suara.'
          : 'Naskah yang sama dibacakan mesin TTS server. Putar di dekat mikrofon pengeras suara masjid atau balai desa.'}
      </p>
      {error && <Notice>{error}</Notice>}
    </div>
  )
}

const REPORT_ICON = { 1: CheckCheck, 2: Truck, 3: RouteOff } as const
const REPORT_LINK = {
  2: { to: '/ops/jemput', label: 'Jemput' },
  3: { to: '/ops/jalan', label: 'Verifikasi' },
} as const

/** Laporan balik dari node (PRD F14): evakuasi selesai, butuh jemput, jalan putus. */
function NodeReports() {
  const q = useData<MeshReport[]>('/api/ops/mesh/reports')
  const handle = usePostTo<MeshReport>()
  const rows = q.data?.data ?? []
  const open = rows.filter((r) => !r.handled_at).length
  return (
    <Panel title="Laporan dari node">
      <DataState pending={q.isPending} error={q.error}>
        {rows.length ? (
          <>
            <p className="road-meta mb-4">{open ? `${open} belum ditangani` : 'Semua laporan sudah ditangani'}</p>
            <div className="node-list">
              {rows.map((r) => {
                const Icon = REPORT_ICON[r.code] ?? Radio
                const link = r.code === 2 || r.code === 3 ? REPORT_LINK[r.code] : null
                return (
                  <article className={`node-card road-card ${r.handled_at ? 'report-done' : ''}`} key={r.id}>
                    <span className={`node-symbol ${r.code === 3 ? 'road-closed' : ''}`}>
                      <Icon aria-hidden="true" />
                    </span>
                    <div className="min-w-0 flex-1">
                      <strong>
                        {r.label}
                        {r.people ? ` · ${r.people} orang` : ''}
                      </strong>
                      <p className="road-meta">
                        Node {r.node_name} · {formatRelatif(r.received_at)}
                        {r.handled_at ? ' · ditangani' : ''}
                      </p>
                      <p className="report-raw">{r.raw}</p>
                    </div>
                    {!r.handled_at && (
                      <div className="report-actions">
                        {link && (
                          <Link className="btn btn-sm" to={link.to}>
                            {link.label}
                          </Link>
                        )}
                        <button
                          className="btn-secondary btn-sm"
                          disabled={handle.isPending}
                          onClick={() =>
                            handle.mutate({ path: `/api/ops/mesh/reports/${r.id}/handle`, body: {} })
                          }
                        >
                          <Check aria-hidden="true" />
                          Selesai
                        </button>
                      </div>
                    )}
                  </article>
                )
              })}
            </div>
          </>
        ) : (
          <p className="road-meta">Belum ada laporan. Node mengirim kode 1 (evakuasi selesai), 2 (butuh jemput), atau 3 (jalan putus).</p>
        )}
        {handle.error && <Notice>{handle.error.message}</Notice>}
      </DataState>
    </Panel>
  )
}

type Pickup = {
  id: string
  name: string
  category: string
  priority: number
  picked_up_at: string | null
}
export function PickupPage() {
  const q = useData<Pickup[]>('/api/ops/vulnerable')
  const plan = usePost<{
    vehicles: { name: string; seats: number; stops: (Partial<Pickup> & {
      household_id?: string; household_code?: string; dusun?: string; persons?: Pickup[]
    })[] }[]
    unassigned?: { persons: Pickup[]; reason: string }[]
    matrix_source?: string
    note?: string
  }>('/api/ops/pickups/plan')
  const waiting = q.data?.data.filter((p) => !p.picked_up_at) ?? []
  return (
    <Screen title="Jemput prioritas" subtitle="Daftar warga rentan sintetis">
      <div className="mb-5 grid gap-3 sm:grid-cols-3">
        <Metric label="Belum terjemput" value={waiting.length} />
        <Metric
          label="Kendaraan direncanakan"
          value={plan.data?.data.vehicles.length ?? '—'}
        />
        <Metric
          label="Kursi direncanakan"
          value={
            plan.data?.data.vehicles.reduce((n, v) => n + v.seats, 0) ?? '—'
          }
        />
      </div>
      <div className="split">
        <Panel>
          <div className="region-step">
            <span>
              <Accessibility className="size-4" aria-hidden="true" />
            </span>
            <h2>Belum terjemput</h2>
          </div>
          <DataState pending={q.isPending} error={q.error}>
            {q.data?.data.map((p) => (
              <PickupRow key={p.id} person={p} />
            ))}
            {q.data && !q.data.data.length && (
              <p className="py-6 text-sm text-batu">
                Tidak ada warga dalam daftar jemput.
              </p>
            )}
          </DataState>
        </Panel>
        <Panel title="Rencana kendaraan">
          <button
            className="btn w-full"
            disabled={plan.isPending}
            onClick={() => plan.mutate({})}
          >
            <Truck aria-hidden="true" />
            {plan.isPending ? 'Menyusun…' : 'Susun rencana contoh'}
          </button>
          {plan.error && <Notice>{plan.error.message}</Notice>}
          {plan.data?.data.matrix_source && <Notice>
            Waktu perjalanan: {plan.data.data.matrix_source === 'valhalla' ? 'mesin rute Valhalla' : 'estimasi, belum diverifikasi mesin rute'}.
          </Notice>}
          {Boolean(plan.data?.data.unassigned?.length) && <Notice>
            {plan.data?.data.unassigned?.reduce((n, stop) => n + stop.persons.length, 0)} warga belum mendapat kendaraan.
            Siapkan kendaraan atau putaran berikutnya.
          </Notice>}
          {plan.data?.data.vehicles.map((v) => (
            <article key={v.name} className="vehicle-plan">
              <header>
                <span>
                  <Truck aria-hidden="true" />
                </span>
                <div>
                  <h3>{v.name}</h3>
                  <p>
                    {v.seats} kursi · {v.stops.length} penjemputan
                  </p>
                </div>
              </header>
              <ol className="route-steps">
                {v.stops.map((p, i) => (
                  <li key={p.household_id ?? p.id ?? i}>
                    <b>{i + 1}</b>
                    <div>
                      <p className="text-sm font-bold">{p.household_code ? `${p.household_code} · ${p.dusun ?? ''}` : p.name}</p>
                      {p.persons ? <ul>{p.persons.map((person) => <li key={person.id}>
                        {person.name} · prioritas {person.priority} · {person.category}
                      </li>)}</ul> : <small>
                        Prioritas {p.priority} · {p.category}
                      </small>}
                    </div>
                  </li>
                ))}
              </ol>
            </article>
          ))}
          {!plan.data && (
            <div className="vehicle-placeholder">
              <Truck aria-hidden="true" />
              <p>Susun rencana untuk melihat urutan jemput.</p>
            </div>
          )}
          <p className="mt-4 text-xs leading-relaxed text-batu">
            {plan.data?.data.note ?? 'Usulan urutan berdasarkan prioritas dan kapasitas. Keputusan tetap pada petugas.'}
          </p>
        </Panel>
      </div>
    </Screen>
  )
}
function PickupRow({ person }: { person: Pickup }) {
  const q = usePost(`/api/ops/pickups/${person.id}/done`)
  return (
    <div className="pickup-row">
      <span className="pickup-priority">
        {String(person.priority).padStart(2, '0')}
      </span>
      <div className="min-w-0 flex-1">
        <strong>{person.name}</strong>
        <p>{person.category}</p>
      </div>
      <button
        className="btn-secondary text-xs"
        disabled={q.isPending || Boolean(person.picked_up_at)}
        onClick={() => {
          if (window.confirm('Konfirmasi warga sudah dijemput?'))
            q.mutate({ confirm: true })
        }}
      >
        <Check aria-hidden="true" />
        {person.picked_up_at ? 'Sudah dijemput' : 'Tandai dijemput'}
      </button>
      {q.error && <Notice>{q.error.message}</Notice>}
    </div>
  )
}

export function LogisticsPage() {
  const { can } = useAuth()
  const q = useData<
    { name: string; people: number; water_l: number; masks: number }[]
  >('/api/ops/recovery/needs', can('bpbd'))
  const rows = q.data?.data ?? []
  function csv() {
    const cell = (value: string | number) =>
      '"' +
      String(value)
        .replace(/^[=+@-]/, "'" + '$&')
        .replaceAll('"', '""') +
      '"'
    const content = [
      'Pengungsian,Orang,Air minum (L),Masker',
      ...rows.map((r) =>
        [r.name, r.people, r.water_l, r.masks].map(cell).join(','),
      ),
    ].join('\n')
    const url = URL.createObjectURL(
      new Blob([content], { type: 'text/csv;charset=utf-8' }),
    )
    const a = document.createElement('a')
    a.href = url
    a.download = 'kebutuhan-logistik.csv'
    a.click()
    URL.revokeObjectURL(url)
  }
  return (
    <Screen
      title="Kebutuhan logistik"
      subtitle="Perkiraan harian berdasarkan komposisi pengungsian"
      action={
        <button className="btn" disabled={!q.data} onClick={csv}>
          <Download aria-hidden="true" />
          Ekspor CSV
        </button>
      }
    >
      <DataState pending={q.isPending} error={q.error}>
        <div className="logistics-summary">
          <div>
            <Users aria-hidden="true" />
            <span>
              Pengungsi terdaftar
              <strong>
                {rows.reduce((n, r) => n + r.people, 0).toLocaleString('id-ID')}
                <small> orang</small>
              </strong>
            </span>
          </div>
          <div>
            <Droplets aria-hidden="true" />
            <span>
              Air minum per hari
              <strong>
                {rows
                  .reduce((n, r) => n + r.water_l, 0)
                  .toLocaleString('id-ID')}
                <small> L</small>
              </strong>
            </span>
          </div>
          <div>
            <Boxes aria-hidden="true" />
            <span>
              Masker per hari
              <strong>
                {rows.reduce((n, r) => n + r.masks, 0).toLocaleString('id-ID')}
              </strong>
            </span>
          </div>
        </div>
        <Panel title="Kebutuhan per pengungsian">
          <div
            className="overflow-auto"
            role="region"
            aria-label="Tabel kebutuhan logistik"
            tabIndex={0}
          >
            <table className="w-full text-left text-sm">
              <thead>
                <tr>
                  <th scope="col">Pengungsian</th>
                  <th scope="col">Orang</th>
                  <th scope="col">Air minum</th>
                  <th scope="col">Masker</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.name}>
                    <td className="font-bold">{r.name}</td>
                    <td className="tabular">{r.people}</td>
                    <td className="tabular">{r.water_l} L</td>
                    <td className="tabular">{r.masks}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-5 text-xs leading-relaxed text-batu">
            Perkiraan kebutuhan berdasarkan rasio standar yang dapat diubah
            BPBD. Rasio latihan 2,5 L air minum/orang/hari, 1 masker/orang/hari.
          </p>
        </Panel>
      </DataState>
    </Screen>
  )
}
