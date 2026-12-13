import { useState } from 'react'
import { Boxes, ChevronDown, Download, Droplets, Tent, Users } from 'lucide-react'
import { useData } from '../../api/operations'
import type { LogisticsNeeds, Shelter } from '../../api/types'
import { useAuth } from '../../auth/context'
import { DataState, Notice, Panel, Screen } from '../../components/Workspace'
import { logisticsCsv } from '../../lib/logistics'

const number = (n: number) => n.toLocaleString('id-ID', { maximumFractionDigits: 1 })
export default function LogisticsPage() {
  const { can } = useAuth()
  const [days, setDays] = useState(1)
  const [shelter, setShelter] = useState('')
  const shelters = useData<Shelter[]>('/api/public/shelters')
  const q = useData<LogisticsNeeds>(`/api/ops/recovery/needs?days=${days}${shelter ? '&shelter_id=' + encodeURIComponent(shelter) : ''}`, can('bpbd'), 30000)
  const data = q.data?.data
  const rows = data?.shelters ?? []
  const water = rows.reduce((total, s) => total + (s.items.find((it) => it.key === 'air_minum')?.jumlah ?? 0), 0)
  function csv() {
    if (!data) return
    const url = URL.createObjectURL(new Blob([logisticsCsv(data, Boolean(q.data?.simulated))], { type: 'text/csv;charset=utf-8' }))
    const a = document.createElement('a')
    a.href = url
    a.download = `kebutuhan-logistik-${data.days}-hari.csv`
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  return <Screen title="Kebutuhan logistik" subtitle="Rencanakan pasokan sesuai penghuni dan kebutuhan khusus"
    action={<button className="btn" disabled={!data || q.isFetching} onClick={csv}><Download aria-hidden="true" />Ekspor CSV</button>}>
    <Panel className="logistics-controls">
      <div><label htmlFor="logistics-shelter">Pengungsian</label>
        <select id="logistics-shelter" value={shelter} onChange={(e) => setShelter(e.target.value)}>
          <option value="">Semua pengungsian</option>{shelters.data?.data.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
        </select>
      </div>
      <div><label htmlFor="logistics-days">Periode kebutuhan</label>
        <select id="logistics-days" value={days} onChange={(e) => setDays(Number(e.target.value))}>
          {Array.from({ length: 30 }, (_, i) => i + 1).map((n) => <option key={n} value={n}>{n} hari</option>)}
        </select>
      </div>
      <p><Boxes aria-hidden="true" />Kebutuhan harian mengikuti periode. Barang sekali pemberian dihitung satu kali.</p>
    </Panel>
    <DataState pending={q.isPending} error={q.error}>
      <div className="logistics-summary">
        <div><Users aria-hidden="true" /><span>Pengungsi terdaftar<strong>{number(rows.reduce((n, s) => n + s.people, 0))}<small> orang</small></strong></span></div>
        <div><Droplets aria-hidden="true" /><span>Air minum · {data?.days} hari<strong>{number(water)}<small> liter</small></strong></span></div>
        <div><Tent aria-hidden="true" /><span>Pengungsian dalam rencana<strong>{rows.length}<small> lokasi</small></strong></span></div>
      </div>
      <div className="logistics-shelters">
        {rows.map((s, index) => <details className="panel supply-card" key={s.shelter_id} open={index === 0}>
          <summary><span className="supply-icon"><Tent aria-hidden="true" /></span><span><strong>{s.shelter}</strong><small>{number(s.people)} orang · {s.items.length} jenis kebutuhan</small></span><ChevronDown aria-hidden="true" /></summary>
          <div className="supply-content">
            <div className="supply-composition">{[
              ['balita', 'Balita'], ['lansia', 'Lansia'], ['disabilitas', 'Disabilitas'], ['ibu_hamil', 'Ibu hamil'],
            ].map(([key, label]) => <span key={key}>{label}<b>{number(s.composition[key] ?? 0)}</b></span>)}</div>
            {!s.people && <p className="field-hint">Belum ada penghuni tercatat pada sesi ini.</p>}
            <table className="supply-table"><caption className="sr-only">Kebutuhan {s.shelter} untuk {data?.days} hari</caption>
              <thead><tr><th scope="col">Kebutuhan</th><th scope="col">Jumlah</th></tr></thead>
              <tbody>{s.items.map((it) => <tr key={it.key}><td><strong>{it.nama}</strong><small>{it.dasar}{it.alasan ? ` · ${it.alasan}` : ''}</small></td><td><b>{number(it.jumlah)}</b><small>{it.satuan}</small></td></tr>)}</tbody>
            </table>
            {!s.vona_active && <p className="field-hint">Masker bersyarat VONA tidak masuk perhitungan pada pengungsian ini.</p>}
          </div>
        </details>)}
      </div>
      {!rows.length && <Notice>Tidak ada pengungsian dalam cakupan rencana ini.</Notice>}
      {data && <p className="calc-label mt-5">{data.label}</p>}
    </DataState>
  </Screen>
}
