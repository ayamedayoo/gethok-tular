import { useCallback, useMemo, useState } from 'react'
import { Link } from 'react-router'
import { Check, MapPin, Radio, RotateCcw, RouteOff, X } from 'lucide-react'
import { useData, usePost, usePostTo } from '../../api/operations'
import type {
  HazardZone,
  MeshReport,
  RoadBlock,
  RouteResult,
} from '../../api/types'
import { useAuth } from '../../auth/context'
import { OperationalMap, type MapPoint } from '../../components/map/OperationalMap'
import { DataState, Notice, Panel, Screen } from '../../components/Workspace'
import { formatRelatif } from '../../lib/time'

// Titik kumpul Kalitengah Lor (OSM): rute contoh untuk melihat dampak penutupan jalan.
const PROBE = { lat: -7.584, lng: 110.458 }

export default function JalanPage() {
  const { can } = useAuth()
  const blocks = useData<RoadBlock[]>('/api/ops/road-blocks')
  const reports = useData<MeshReport[]>('/api/ops/mesh/reports')
  const zones = useData<HazardZone[]>('/api/ops/zones')
  const probe = useData<RouteResult>(
    `/api/public/route?from=${PROBE.lat},${PROBE.lng}&to=auto&mode=foot`,
    true,
    15000,
  )
  const create = usePost<RoadBlock>('/api/ops/road-blocks')
  const act = usePostTo<RoadBlock>()
  const [pick, setPick] = useState<{ lat: number; lng: number } | null>(null)
  const [note, setNote] = useState('')
  const onPoint = useCallback((lat: number, lng: number) => setPick({ lat, lng }), [])

  const rows = blocks.data?.data ?? []
  const pending = rows.filter((b) => b.status === 'perlu_verifikasi')
  const active = rows.filter((b) => b.status === 'disetujui')
  const nodeOf = (b: RoadBlock) =>
    reports.data?.data.find((r) => r.road_block_id === b.id)?.node_name
  const points = useMemo<MapPoint[]>(
    () => (pick ? [{ name: 'Titik baru', lat: pick.lat, lng: pick.lng, kind: 'location' }] : []),
    [pick],
  )
  const verifier = can('bpbd')
  // Catatan blok dari node berisi id node; judul yang dibaca petugas cukup "Jalan putus".
  const titleOf = (b: RoadBlock) => (b.source === 'mesh' || !b.note ? 'Jalan putus' : b.note)

  function run(b: RoadBlock, action: 'approve' | 'reject' | 'open') {
    const what = titleOf(b).toLowerCase()
    const text = {
      approve: `Setujui penutupan "${what}"? Rute warga akan menghindari ruas ini.`,
      reject: `Tolak laporan "${what}"? Ruas ini tetap dipakai rute.`,
      open: `Buka kembali "${what}"? Rute warga boleh melewati ruas ini lagi.`,
    }[action]
    if (!window.confirm(text)) return
    act.mutate({ path: `/api/ops/road-blocks/${b.id}/${action}`, body: { confirm: true } })
  }

  function submit() {
    if (!pick) return
    const ask = verifier
      ? 'Tandai jalan putus di titik ini? Rute warga langsung menghindari ruas ini.'
      : 'Kirim laporan jalan putus? BPBD akan memverifikasi sebelum rute berubah.'
    if (!window.confirm(ask)) return
    create.mutate(
      { lat: +pick.lat.toFixed(6), lng: +pick.lng.toFixed(6), note: note.trim() || undefined },
      {
        onSuccess: () => {
          setPick(null)
          setNote('')
        },
      },
    )
  }

  const route = probe.data?.data
  return (
    <Screen title="Jalan putus" subtitle="Rute warga menghindari ruas yang sudah disetujui">
      <div className="split">
        <div className="location-map">
          <OperationalMap
            zones={zones.data?.data ?? []}
            blocks={rows}
            route={route?.geometry}
            points={points}
            onPoint={onPoint}
          />
          <ul className="road-legend" aria-label="Keterangan peta">
            <li><i className="legend-block" /> Ditutup</li>
            <li><i className="legend-block pending" /> Perlu verifikasi</li>
            <li><i className="legend-route" /> Rute contoh dari Kalitengah Lor</li>
          </ul>
          {route && (
            <p className="calc-label mt-2">
              <RouteOff aria-hidden="true" />
              Rute contoh {(route.distance_m / 1000).toLocaleString('id-ID', { maximumFractionDigits: 1 })} km
              ke {route.destination.name}. Usulan rute. Ikuti arahan petugas di lapangan.
            </p>
          )}
          {probe.error && <Notice>{probe.error.message}</Notice>}
        </div>

        <Panel>
          <div className="network-summary">
            <RouteOff aria-hidden="true" />
            <div>
              <p>Ruas ditutup</p>
              <strong>{active.length}</strong>
            </div>
            {pending.length > 0 && (
              <span className="network-example">{pending.length} perlu verifikasi</span>
            )}
          </div>

          <DataState pending={blocks.isPending} error={blocks.error}>
            {pending.length > 0 && (
              <section aria-labelledby="road-pending">
                <h3 id="road-pending" className="road-heading">Perlu verifikasi</h3>
                <div className="node-list">
                  {pending.map((b) => (
                    <article className="node-card road-card" key={b.id}>
                      <span className="node-symbol">
                        {b.source === 'mesh' ? <Radio aria-hidden="true" /> : <MapPin aria-hidden="true" />}
                      </span>
                      <div className="min-w-0 flex-1">
                        <strong>{titleOf(b)}</strong>
                        <p className="road-meta">
                          {b.source === 'mesh'
                            ? `Laporan node ${nodeOf(b) ?? 'kentongan'}`
                            : 'Laporan perangkat desa'}{' '}
                          · {formatRelatif(b.created_at)}
                        </p>
                        {verifier && (
                          <div className="mt-3 flex flex-wrap gap-2">
                            <button
                              className="btn btn-sm"
                              disabled={act.isPending}
                              onClick={() => run(b, 'approve')}
                            >
                              <Check aria-hidden="true" />
                              Setujui
                            </button>
                            <button
                              className="btn-secondary btn-sm"
                              disabled={act.isPending}
                              onClick={() => run(b, 'reject')}
                            >
                              <X aria-hidden="true" />
                              Tolak
                            </button>
                          </div>
                        )}
                      </div>
                    </article>
                  ))}
                </div>
              </section>
            )}

            <section aria-labelledby="road-active" className="mt-5">
              <h3 id="road-active" className="road-heading">Berlaku</h3>
              {active.length ? (
                <div className="node-list">
                  {active.map((b) => (
                    <article className="node-card road-card" key={b.id}>
                      <span className="node-symbol road-closed">
                        <RouteOff aria-hidden="true" />
                      </span>
                      <div className="min-w-0 flex-1">
                        <strong>{titleOf(b)}</strong>
                        <p className="road-meta">
                          {b.source === 'mesh' ? `Dari node ${nodeOf(b) ?? 'kentongan'}` : 'Ditandai petugas'} ·{' '}
                          {formatRelatif(b.created_at)}
                        </p>
                      </div>
                      {verifier && (
                        <button
                          className="btn-secondary btn-sm"
                          disabled={act.isPending}
                          onClick={() => run(b, 'open')}
                        >
                          <RotateCcw aria-hidden="true" />
                          Buka
                        </button>
                      )}
                    </article>
                  ))}
                </div>
              ) : (
                <p className="road-meta">Belum ada ruas yang ditutup.</p>
              )}
            </section>
            {act.error && <Notice>{act.error.message}</Notice>}
          </DataState>

          <section aria-labelledby="road-new" className="road-form">
            <h3 id="road-new" className="road-heading">Tandai jalan putus</h3>
            <p className="road-meta">
              {pick
                ? `Titik ${pick.lat.toFixed(5)}, ${pick.lng.toFixed(5)}`
                : 'Klik ruas jalan di peta.'}
            </p>
            <label htmlFor="road-note" className="mt-3">Keterangan</label>
            <input
              id="road-note"
              maxLength={300}
              value={note}
              placeholder="Mis. jembatan tertimbun material"
              onChange={(e) => setNote(e.target.value)}
            />
            <button className="btn mt-4 w-full" disabled={!pick || create.isPending} onClick={submit}>
              <RouteOff aria-hidden="true" />
              {verifier ? 'Tutup ruas ini' : 'Laporkan ke BPBD'}
            </button>
            {create.error && <Notice>{create.error.message}</Notice>}
          </section>

          <p className="calc-label mt-5">
            Rute menjauhi ruas yang disetujui sejauh 50 m. Laporan node dan perangkat desa menunggu verifikasi BPBD.{' '}
            <Link to="/ops/kentongan" className="underline">Laporan node</Link>
          </p>
        </Panel>
      </div>
    </Screen>
  )
}
