import { useState } from 'react'
import { Link } from 'react-router'
import { Accessibility, MapPinned, Radio, RouteOff, Tent, Truck } from 'lucide-react'
import { useData } from '../../api/operations'
import type { HazardZone, MeshReport, RoadBlock, Shelter, Vehicle } from '../../api/types'
import { useAuth } from '../../auth/context'
import { hasPosition } from '../../lib/mapPosition'
import { formatRelatif } from '../../lib/time'
import { OperationalMap, type MapPoint } from './OperationalMap'

export function OperationsOverview({ zones, shelters }: { zones: HazardZone[]; shelters: Shelter[] }) {
  const { can } = useAuth()
  const permitted = can('desa', 'bpbd')
  const vehicles = useData<Vehicle[]>('/api/ops/vehicles', permitted)
  const roads = useData<RoadBlock[]>('/api/ops/road-blocks', permitted)
  const reports = useData<MeshReport[]>('/api/ops/mesh/reports?open_only=true', permitted)
  const [visible, setVisible] = useState({ shelters: true, vehicles: true, roads: true, reports: true })
  const fleet = vehicles.data?.data ?? []
  const open = reports.data?.data ?? []
  const blocks = (roads.data?.data ?? []).filter((b) => b.status === 'disetujui' || b.status === 'perlu_verifikasi')
  const points: MapPoint[] = [
    ...(visible.shelters ? shelters.filter(hasPosition).map((s) => ({ ...s, kind: 'shelter' as const, warning: s.in_zone, detail: `${s.occupied}/${s.capacity} orang${s.in_zone ? ' · Dalam zona aktif' : ''}`, href: '/ops/posko' })) : []),
    ...(visible.vehicles ? fleet.filter(hasPosition).map((v) => ({ ...v, kind: 'vehicle' as const, detail: `${v.seats} kursi${v.wheelchair ? ' · Akses kursi roda' : ''} · ${v.status}. Posisi terdaftar, bukan pelacakan GPS langsung.`, href: '/ops/jemput' })) : []),
    ...(visible.reports ? open.filter(hasPosition).map((r) => ({ ...r, name: `${r.node_name} · ${r.label}`, kind: 'report' as const, warning: !r.handled_at, detail: `${r.people == null ? '' : r.people + ' orang · '}${formatRelatif(r.received_at)}`, href: r.code === 3 ? '/ops/jalan' : '/ops/kentongan' })) : []),
  ]
  const filters: { key: keyof typeof visible; label: string; count: number; Icon: typeof Tent }[] = [
    { key: 'shelters', label: 'Pengungsian', count: shelters.length, Icon: Tent },
    ...(permitted ? [
      { key: 'vehicles' as const, label: 'Kendaraan', count: fleet.length, Icon: Truck },
      { key: 'roads' as const, label: 'Jalan putus', count: blocks.length, Icon: RouteOff },
      { key: 'reports' as const, label: 'Laporan terbuka', count: open.length, Icon: Radio },
    ] : []),
  ]
  const failed = [vehicles.error && 'kendaraan', roads.error && 'jalan putus', reports.error && 'laporan mesh'].filter(Boolean)
  const loading = permitted && [vehicles, roads, reports].some((q) => q.isPending)
  return <section className="operation-overview" aria-labelledby="operation-map-title">
    <header><div><MapPinned aria-hidden="true" /><h2 id="operation-map-title">Peta koordinasi</h2></div><span>{loading ? 'Memuat lapisan…' : 'Pilih lapisan'}</span></header>
    <div className="operation-filters" aria-label="Lapisan peta koordinasi">{filters.map(({ key, label, count, Icon }) =>
      <button key={key} type="button" aria-pressed={visible[key]} onClick={() => setVisible((v) => ({ ...v, [key]: !v[key] }))}>
        <Icon aria-hidden="true" /><span>{label}</span><b>{count}</b>
      </button>,
    )}</div>
    <OperationalMap zones={zones} points={points} blocks={visible.roads ? blocks : []} />
    <div className="operation-caption"><span><i className="legend-zone" />Zona aktif / draf</span><span><i className="legend-block" />Putus-putus: perlu verifikasi</span></div>
    {failed.length > 0 && <p className="field-error" role="alert">Lapisan {failed.join(', ')} gagal dimuat. Lapisan lain tetap tersedia.</p>}
    {permitted && <div className="operation-register">
      <h3><Truck aria-hidden="true" />Armada terdaftar <span>{fleet.length}</span></h3>
      {fleet.map((v) => <Link key={v.id} to="/ops/jemput" className="vehicle-row">
        <span><strong>{v.name}</strong><small>{v.seats} kursi · {v.status}{v.wheelchair && <Accessibility aria-label="Akses kursi roda" />}</small></span>
        <span className={`position-badge ${hasPosition(v) ? 'located' : ''}`}>{hasPosition(v) ? 'Ada posisi' : 'Posisi belum tersedia'}</span>
      </Link>)}
      {!fleet.length && !loading && !vehicles.error && <p className="field-hint">Belum ada kendaraan terdaftar.</p>}
      <p className="field-hint">Posisi terdaftar; bukan pelacakan GPS langsung. Laporan tanpa koordinat tersedia di daftar kentongan.</p>
      {open.length > 0 && <Link to="/ops/kentongan" className="operation-report-link"><Radio aria-hidden="true" />{open.length} laporan belum ditangani<span>Periksa →</span></Link>}
    </div>}
  </section>
}
