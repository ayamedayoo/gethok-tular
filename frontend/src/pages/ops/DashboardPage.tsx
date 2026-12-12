import { Link } from 'react-router'
import { ProgressRing } from '../../components/ProgressRing'
import { Radio, ClipboardCheck, Info } from 'lucide-react'
import { useData, usePost } from '../../api/operations'
import type {
  DashboardSummary,
  EvacProgress,
  HazardZone,
  Shelter,
} from '../../api/types'
import { OperationalMap } from '../../components/map/OperationalMap'
import {
  DataSource,
  DataState,
  Metric,
  Notice,
  ShelterLoad,
  Panel,
  Percent,
  Screen,
} from '../../components/Workspace'

export default function DashboardPage() {
  const q = useData<DashboardSummary>('/api/ops/dashboard/summary')
  const progress = useData<EvacProgress | null>(
    '/api/ops/evac-progress?volcano_code=MER',
  )
  const zones = useData<HazardZone[]>('/api/ops/zones')
  const shelters = useData<Shelter[]>('/api/public/shelters')
  const announce = usePost('/api/ops/announce')
  const d = q.data?.data
  const p = progress.data?.data
  return (
    <Screen
      title="Ringkasan wilayah"
      subtitle="Cangkringan, Sleman"
      action={
        <Link className="btn" to="/ops/absen">
          <ClipboardCheck aria-hidden="true" />
          Buka absen evakuasi
        </Link>
      }
    >
      <DataState pending={q.isPending} error={q.error}>
        {d && (
          <>
            <div className="mb-5 grid grid-cols-2 gap-3 xl:grid-cols-4">
              <Metric label="Kabar dalam 24 jam" value={d.alerts_24h} />
              <Metric label="Pengungsi terdaftar" value={d.evacuees} />
              <Metric
                label="Warga rentan belum dijemput"
                value={d.vulnerable_waiting}
              />
              <Metric
                label="Kentongan online"
                value={`${d.mesh_nodes_online}${d.mesh_nodes_total == null ? '' : '/' + d.mesh_nodes_total}`}
              />
            </div>
            <div className="split">
              <OperationalMap
                zones={zones.data?.data ?? []}
                points={
                  shelters.data?.data.map((s) => ({
                    ...s,
                    kind: 'shelter',
                    warning: s.in_zone,
                  })) ?? []
                }
              />
              <Panel title="Pelaksanaan evakuasi">
                {p ? (
                  <>
                    <div className="dashboard-progress">
                      <ProgressRing
                        safe={p.totals.safe_households}
                        total={p.totals.households}
                      />
                      <div>
                        <span>Belum tercatat aman</span>
                        <strong>
                          {p.totals.households - p.totals.safe_households}
                          <small> KK</small>
                        </strong>
                        <p>{p.totals.new_households} KK baru masuk zona</p>
                      </div>
                    </div>
                    <p className="mb-3 mt-5 text-xs font-semibold text-batu">
                      {p.episode.zone_label}
                    </p>
                    <Percent
                      safe={p.totals.safe_households}
                      total={p.totals.households}
                    />
                    <Link to="/ops/absen" className="btn-secondary mt-5">
                      Periksa per dusun
                    </Link>
                  </>
                ) : (
                  <p className="text-batu">
                    Belum ada episode aktif. Admin dapat mengaktifkan latihan.
                  </p>
                )}
                <p className="mt-5 text-xs text-batu">
                  Sistem {d.system} · kuota{' '}
                  {d.quota
                    ? `${d.quota.used.toLocaleString('id-ID')} / ${d.quota.limit.toLocaleString('id-ID')}`
                    : 'tersedia untuk admin'}
                </p>
                <p className="calc-label mt-3">
                  <Info aria-hidden="true" />
                  Angka operasional dihitung Gethok Tular.
                </p>
                <DataSource
                  attribution={q.data?.attribution}
                  simulated={q.data?.simulated}
                />
              </Panel>
            </div>
            <div className="mt-5 grid gap-5 lg:grid-cols-2">
              <Panel title="Kabar terbaru">
                <p className="font-bold">Merapi · laporan aktivitas</p>
                <p className="my-3 text-sm">
                  Tinjau rekomendasi dan draf zona kerja sebelum meneruskan
                  pengumuman.
                </p>
                <div className="flex flex-wrap gap-3">
                  <Link to="/ops/zona" className="btn-secondary">
                    Periksa zona
                  </Link>
                  <Link to="/kabar/A1F3" className="btn-secondary">
                    Baca kabar
                  </Link>
                  <button
                    className="btn"
                    disabled={announce.isPending}
                    onClick={() => {
                      if (
                        window.confirm(
                          '[SIMULASI] Merapi L3. Radius 7 km dari puncak. Sumber MAGMA-PVMBG, bukan kanal resmi. Kirim latihan ke kentongan?',
                        )
                      )
                        announce.mutate({
                          alert_id: 'A1F3',
                          node_group: '3404070',
                          confirm: true,
                        })
                    }}
                  >
                    <Radio aria-hidden="true" />
                    Umumkan ke kentongan
                  </button>
                  <Link className="btn-secondary" to="/ops/kentongan">
                    Naskah pengumuman
                  </Link>
                </div>
                {announce.isSuccess && (
                  <p role="status" className="mt-3 text-sm text-nila">
                    Pesan latihan tercatat. Periksa panel kentongan untuk status
                    contoh.
                  </p>
                )}
                {announce.error && <Notice>{announce.error.message}</Notice>}
              </Panel>
              <Panel title="Pengungsian">
                {shelters.data?.data.map((s) => (
                  <ShelterLoad
                    key={s.id}
                    name={s.name}
                    occupied={s.occupied}
                    capacity={s.capacity}
                    inZone={s.in_zone}
                  />
                ))}
              </Panel>
            </div>
          </>
        )}
      </DataState>
    </Screen>
  )
}
