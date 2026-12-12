import { useData, usePost } from '../../api/operations'
import { useState } from 'react'
import { DataState, Notice, Panel, Screen } from '../../components/Workspace'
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
  const script =
    'Perhatian, warga Kecamatan Cangkringan.\nMenurut MAGMA Indonesia dari PVMBG, pada 12/12/2026 09.12 WIB, Gunung Merapi berstatus Level III (Siaga).\nRekomendasi resmi: Masyarakat agar tidak melakukan kegiatan apa pun di daerah potensi bahaya dalam radius 7 km dari puncak Gunung Merapi.\nIkuti arahan petugas desa dan BPBD. Pengumuman ini diteruskan, bukan peringatan resmi PVMBG.'
  return (
    <Screen
      title="Kentongan desa"
      subtitle="Pratinjau pengiriman pada jaringan contoh"
    >
      <div className="split">
        <Panel title="Node desa">
          <DataState pending={q.isPending} error={q.error}>
            {q.data?.data.map((n) => (
              <div className="border-t border-garis py-4" key={n.id}>
                <strong>{n.name}</strong>
                <p className="mt-1 text-sm">
                  {n.online ? 'Online' : 'Offline'} · baterai {n.battery}% ·{' '}
                  {n.ack ? 'ACK contoh diterima' : 'Belum menerima pesan'}
                </p>
              </div>
            ))}
            <button
              className="btn mt-4"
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
              Umumkan ke kentongan
            </button>
            {action.error && <Notice>{action.error.message}</Notice>}
          </DataState>
        </Panel>
        <Panel title="Naskah pengumuman">
          <p className="mb-3 text-xs font-bold text-sim">
            NASKAH SKENARIO LATIHAN
          </p>
          <p className="whitespace-pre-line text-sm leading-relaxed">
            {script}
          </p>
          <button
            className="btn-secondary mt-4"
            onClick={async () => {
              try {
                await navigator.clipboard.writeText('[SIMULASI]\n' + script)
                setMessage('Naskah disalin.')
              } catch {
                setMessage('Pilih teks naskah untuk menyalinnya.')
              }
            }}
          >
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
  return (
    <Screen title="Jemput prioritas" subtitle="Daftar warga rentan sintetis">
      <div className="split">
        <Panel title="Belum terjemput">
          <DataState pending={q.isPending} error={q.error}>
            {q.data?.data.map((p) => (
              <PickupRow key={p.id} person={p} />
            ))}
          </DataState>
        </Panel>
        <Panel title="Rencana kendaraan">
          <button
            className="btn"
            disabled={plan.isPending}
            onClick={() => plan.mutate({})}
          >
            Susun rencana contoh
          </button>
          {plan.error && <Notice>{plan.error.message}</Notice>}
          {plan.data?.data.vehicles.map((v) => (
            <div key={v.name} className="mt-4 border-t border-garis pt-3">
              <strong>
                {v.name} · {v.seats} kursi
              </strong>
              <ol className="mt-2 list-inside list-decimal text-sm">
                {v.stops.map((p) => (
                  <li key={p.id}>
                    {p.name} · prioritas {p.priority}
                  </li>
                ))}
              </ol>
            </div>
          ))}
          <p className="mt-4 text-xs text-batu">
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
    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-garis py-3">
      <div>
        <strong>{person.name}</strong>
        <p className="text-xs text-batu">
          {person.category} · prioritas {person.priority}
        </p>
      </div>
      <button
        className="btn-secondary text-xs"
        disabled={q.isPending}
        onClick={() => {
          if (window.confirm('Konfirmasi warga sudah dijemput?'))
            q.mutate({ confirm: true })
        }}
      >
        Sudah dijemput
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
  function csv() {
    const rows = q.data?.data ?? []
    const content = [
      'Pengungsian,Orang,Air minum (L),Masker',
      ...rows.map((r) => [r.name, r.people, r.water_l, r.masks].join(',')),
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
          Ekspor CSV
        </button>
      }
    >
      <DataState pending={q.isPending} error={q.error}>
        <Panel>
          <div className="overflow-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr>
                  <th>Pengungsian</th>
                  <th>Orang</th>
                  <th>Air minum</th>
                  <th>Masker</th>
                </tr>
              </thead>
              <tbody>
                {q.data?.data.map((r) => (
                  <tr key={r.name}>
                    <td>{r.name}</td>
                    <td>{r.people}</td>
                    <td>{r.water_l} L</td>
                    <td>{r.masks}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-5 text-xs text-batu">
            Perkiraan kebutuhan berdasarkan rasio standar yang dapat diubah
            BPBD. Rasio latihan 2,5 L air minum/orang/hari, 1 masker/orang/hari.
          </p>
        </Panel>
      </DataState>
    </Screen>
  )
}
