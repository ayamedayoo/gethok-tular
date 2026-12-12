import { useState } from 'react'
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
  Truck,
  Users,
  Wifi,
  WifiOff,
} from 'lucide-react'
import { useData, usePost } from '../../api/operations'
import {
  DataState,
  Metric,
  Notice,
  Panel,
  Screen,
} from '../../components/Workspace'
import { useAuth } from '../../auth/context'

type Node = {
  id: string
  name: string
  online: boolean
  battery: number
  ack: boolean
}
export function KentonganPage() {
  const q = useData<Node[]>('/api/ops/mesh/nodes')
  const action = usePost('/api/ops/announce')
  const [message, setMessage] = useState('')
  const nodes = q.data?.data ?? []
  const script =
    'Perhatian, warga Kecamatan Cangkringan.\nMenurut MAGMA Indonesia dari PVMBG, pada 12/12/2026 09.12 WIB, Gunung Merapi berstatus Level III (Siaga).\nRekomendasi resmi: Masyarakat agar tidak melakukan kegiatan apa pun di daerah potensi bahaya dalam radius 7 km dari puncak Gunung Merapi.\nIkuti arahan petugas desa dan BPBD. Pengumuman ini diteruskan, bukan peringatan resmi PVMBG.'
  return (
    <Screen
      title="Kentongan desa"
      subtitle="Pratinjau pengiriman pada jaringan contoh"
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
            <span className="network-example">Jaringan contoh</span>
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
                            width: `${Math.max(0, Math.min(100, n.battery))}%`,
                          }}
                        />
                      </span>
                      <b>{n.battery}%</b>
                    </div>
                    <p className="node-ack">
                      {n.ack ? (
                        <CheckCheck aria-hidden="true" />
                      ) : (
                        <Radio aria-hidden="true" />
                      )}
                      {n.ack ? 'ACK contoh diterima' : 'Belum menerima pesan'}
                    </p>
                  </div>
                </article>
              ))}
            </div>
            <button
              className="btn mt-5 w-full"
              disabled={action.isPending}
              onClick={() => {
                if (
                  window.confirm(
                    '[SIMULASI] GT|A1F3|MERAPI L3|Radius 7km dr puncak|12/12 09:12|MAGMA-PVMBG bukan kanal resmi\n\nKonfirmasi kirim ke node contoh?',
                  )
                )
                  action.mutate({
                    confirm: true,
                    alert_id: 'A1F3',
                    node_group: '3404070',
                  })
              }}
            >
              <Radio aria-hidden="true" />
              Umumkan ke kentongan
            </button>
            {action.error && <Notice>{action.error.message}</Notice>}
          </DataState>
        </Panel>
        <Panel title="Naskah pengumuman">
          <span className="pill mb-4">Skenario latihan</span>
          <div className="announcement-script">
            <Radio aria-hidden="true" />
            <p className="teks-verbatim text-sm leading-[1.8]">{script}</p>
          </div>
          <button
            className="btn-secondary mt-5"
            onClick={async () => {
              try {
                await navigator.clipboard.writeText('[SIMULASI]\n' + script)
                setMessage('Naskah disalin.')
              } catch {
                setMessage('Pilih teks naskah untuk menyalinnya.')
              }
            }}
          >
            <Clipboard aria-hidden="true" />
            Salin naskah
          </button>
          <p role="status" className="mt-3 text-sm">
            {message}
          </p>
        </Panel>
      </div>
    </Screen>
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
    vehicles: { name: string; seats: number; stops: Pickup[] }[]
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
                  <li key={p.id}>
                    <b>{i + 1}</b>
                    <div>
                      <p className="text-sm font-bold">{p.name}</p>
                      <small>
                        Prioritas {p.priority} · {p.category}
                      </small>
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
            Urutan contoh berdasarkan prioritas dan kapasitas. Waktu tempuh dan
            optimasi kendaraan menunggu mesin rute backend.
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
