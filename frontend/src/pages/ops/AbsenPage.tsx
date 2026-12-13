import { ProgressRing } from '../../components/ProgressRing'
import { useState } from 'react'
import { Link } from 'react-router'
import { Download, Printer } from 'lucide-react'
import { api } from '../../api/client'
import { useAuth } from '../../auth/context'
import { useData, usePost } from '../../api/operations'
import type { EvacProgress, HazardZone, HouseholdRow } from '../../api/types'
import { OperationalMap } from '../../components/map/OperationalMap'
import {
  DataSource,
  DataState,
  Metric,
  Notice,
  Panel,
  Percent,
  Screen,
} from '../../components/Workspace'
import { formatWaktu } from '../../lib/time'

const LABEL =
  'Angka ini dihitung Gethok Tular dari data check-in dan laporan petugas, bukan data resmi PVMBG.'

function HouseholdAction({ home }: { home: HouseholdRow }) {
  const action = usePost(`/api/ops/households/${home.id}/self-evacuated`)
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-garis py-3">
      <div>
        <strong>{home.head_name}</strong>
        <p className="font-mono text-xs text-batu">
          {home.code} · {home.members} jiwa
        </p>
        <p className="text-xs">
          {home.status === 'perlu_pindah'
            ? 'Harus pindah dari pengungsian dalam zona'
            : 'Belum tercatat aman'}
          {home.vulnerable.length > 0 ? ' · Ada warga rentan' : ''}
        </p>
      </div>
      {home.status === 'perlu_pindah' ? <Link className="btn-secondary" to="/ops/posko">Catat kepindahan di posko</Link> : <button
        className="btn-secondary text-xs"
        disabled={action.isPending}
        onClick={() => {
          if (
            window.confirm(
              `Pastikan keluarga ${home.head_name} sudah mengungsi ke kerabat di luar zona. Tandai mengungsi mandiri?`,
            )
          )
            action.mutate({ confirm: true })
        }}
      >
        Tandai mengungsi mandiri
      </button>}
      {action.error && <Notice>{action.error.message}</Notice>}
    </div>
  )
}
export default function AbsenPage() {
  const { can } = useAuth()
  const [reportError, setReportError] = useState('')
  const [downloading, setDownloading] = useState(false)
  const [selected, setSelected] = useState('')
  const q = useData<EvacProgress | null>(
    '/api/ops/evac-progress?volcano_code=MER',
  )
  const zones = useData<HazardZone[]>('/api/ops/zones')
  const p = q.data?.data
  const households = useData<HouseholdRow[]>(
    `/api/ops/evac-progress/${p?.episode.id ?? ''}/households?dusun=${encodeURIComponent(selected)}`,
    Boolean(selected && p),
  )
  async function downloadReport() {
    if (!p) return
    setDownloading(true)
    setReportError('')
    try {
      const content = await api.get<string>(`/api/ops/evac-progress/${p.episode.id}/report.md`)
      const url = URL.createObjectURL(new Blob([content], { type: 'text/markdown;charset=utf-8' }))
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = `laporan-evakuasi-${p.episode.volcano_code}.md`
      anchor.click()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (error) {
      setReportError(error instanceof Error ? error.message : 'Laporan belum dapat diunduh.')
    } finally { setDownloading(false) }
  }
  return (
    <Screen
      title="Absen evakuasi"
      subtitle={`${p?.episode.volcano_name ?? 'Merapi'} · sesuai cakupan akun petugas`}
      action={
        p && (
          <div className="flex flex-wrap gap-2 no-print"><button className="btn-secondary" aria-label="Cetak laporan" onClick={() => window.print()}>
            <Printer className="size-4" />
            Cetak
          </button>
          {can('bpbd') && <button className="btn-secondary" disabled={downloading} onClick={downloadReport}>
            <Download aria-hidden="true" /> Unduh laporan
          </button>}</div>
        )
      }
    >
      <DataState pending={q.isPending} error={q.error} empty={!p}>
        {p && (
          <>
            <div className="print-only mb-6">
              <h2 className="text-xl font-bold">
                Laporan Pelaksanaan Rekomendasi
              </h2>
              <p>Dicetak {formatWaktu(new Date().toISOString())}</p>
            </div>
            <div className="split">
              <div className="no-print">
                <OperationalMap
                  zones={zones.data?.data ?? []}
                  points={p.dusun.map((v) => ({
                    name: v.name,
                    lat: v.lat,
                    lng: v.lng,
                    warning: v.is_new,
                  }))}
                />
                <p className="mt-2 text-xs text-batu">
                  Garis putus-putus zona awal · ungu zona kerja · titik
                  referensi dusun © OpenStreetMap
                </p>
              </div>
              <Panel className="evac-panel">
                <div className="evac-panel-top">
                  <p>Perubahan zona kerja</p>
                  <h2>
                    {p.episode.previous_zone_label && p.episode.previous_zone_label !== p.episode.zone_label
                      ? `${p.episode.previous_zone_label} → ${p.episode.zone_label}` : p.episode.zone_label}
                  </h2>
                  <small>
                    {p.episode.zone_label} ·{' '}
                    {p.episode.simulated ? 'Skenario latihan' : 'Data contoh'}
                  </small>
                </div>
                <details className="source-details no-print my-4">
                  <summary>Lihat rekomendasi sumber</summary>
                  <blockquote>{p.episode.recommendation_text}</blockquote>
                </details>
                <blockquote className="print-only">
                  {p.episode.recommendation_text}
                </blockquote>
                <div className="evac-overview">
                  <ProgressRing
                    safe={p.totals.safe_households}
                    total={p.totals.households}
                  />
                  <div>
                    <span className="text-sm text-batu">
                      Belum tercatat aman
                    </span>
                    <strong className="block text-4xl font-extrabold">
                      {p.totals.households - p.totals.safe_households}{' '}
                      <span className="text-base">KK</span>
                    </strong>
                    <p className="mt-2 text-sm text-berubah">
                      {p.totals.new_households} KK baru masuk zona
                    </p>
                  </div>
                </div>
                <div className="my-4 grid grid-cols-2 gap-3">
                  <Metric
                    label="Keluarga dalam zona"
                    value={p.totals.households}
                  />
                  <Metric
                    label="Jiwa dalam zona"
                    value={p.totals.people.toLocaleString('id-ID')}
                  />
                </div>
                <Percent
                  safe={p.totals.safe_households}
                  total={p.totals.households}
                />
                <p className="mt-4 text-xs text-batu">{LABEL}</p>
                <DataSource
                  attribution={q.data?.attribution}
                  simulated={q.data?.simulated}
                />
              </Panel>
            </div>
            <div className="mt-5 grid gap-5 lg:grid-cols-2">
              {[true, false].map((isNew) => (
                <Panel
                  key={String(isNew)}
                  title={isNew ? 'Baru masuk zona' : 'Zona lama'}
                >
                  {p.dusun
                    .filter((d) => d.is_new === isNew)
                    .map((d) => (
                      <button
                        type="button"
                        key={d.name}
                        aria-pressed={selected === d.name}
                        onClick={() => setSelected(d.name)}
                        className="village-row"
                      >
                        <span className="mb-2 flex items-center justify-between">
                          <strong>{d.name}</strong>
                          <span className="text-xs text-batu">{d.desa}</span>
                        </span>
                        <Percent
                          safe={d.safe + d.self_evacuated}
                          total={d.households}
                        />
                        {d.done_at && (
                          <span className="mt-2 block text-xs font-bold text-nila">
                            Selesai {formatWaktu(d.done_at)}
                          </span>
                        )}
                      </button>
                    ))}
                  {!p.dusun.some((d) => d.is_new === isNew) && (
                    <p className="text-sm text-batu">
                      Draf zona tambahan belum disetujui.
                    </p>
                  )}
                </Panel>
              ))}
            </div>
            {selected && (
              <div className="no-print mt-5">
                <Panel title={`Keluarga belum aman · ${selected}`}>
                  <DataState
                    pending={households.isPending}
                    error={households.error}
                  >
                    {households.data?.data.filter((h) => h.status === 'belum' || h.status === 'perlu_pindah').map((h) => (
                      <HouseholdAction key={h.id} home={h} />
                    ))}
                    {households.data?.data.length === 0 && (
                      <p>Semua keluarga di dusun ini sudah tercatat aman.</p>
                    )}
                  </DataState>
                </Panel>
              </div>
            )}
            <div className="mt-5 grid gap-5 lg:grid-cols-2">
              <Panel title="Pengungsian dalam zona">
                {p.shelters_in_zone.length ? (
                  p.shelters_in_zone.map((s) => (
                    <div key={s.id}>
                      <strong>{s.name}</strong>
                      <p className={`mt-2 ${s.occupants ? 'text-berubah' : 'text-batu'}`}>
                        {s.occupants ? `${s.occupants} penghuni perlu dipindahkan` : 'Kosong · tetap berada di dalam zona'}
                      </p>
                      <Link
                        className="btn-secondary no-print mt-3"
                        to="/ops/posko"
                      >
                        Buka posko
                      </Link>
                    </div>
                  ))
                ) : (
                  <p className="text-sm text-batu">
                    Tidak ada pengungsian tambahan di zona aktif.
                  </p>
                )}
              </Panel>
              <Panel title="Tonggak pelaksanaan">
                <p className="text-sm">
                  Mulai {formatWaktu(p.episode.started_at)}
                </p>
                {[50, 90, 100].map((target) => {
                  const entry = p.timeline.find((t) => t.percent >= target)
                  return (
                    <p
                      className="mt-3 flex justify-between text-sm"
                      key={target}
                    >
                      <strong>{target}% aman</strong>
                      <span>
                        {entry ? formatWaktu(entry.at) : 'Belum tercapai'}
                      </span>
                    </p>
                  )
                })}
                <p className="mt-4 text-sm">
                  {p.totals.vulnerable_picked} dari {p.totals.vulnerable} warga
                  rentan tercatat dijemput.
                </p>
              </Panel>
            </div>
            <div className="print-only mt-5">
              <h2 className="font-bold">Ringkasan pelaksanaan</h2>
              <p>
                {p.totals.households - p.totals.safe_households} KK belum aman.{' '}
                {LABEL}
              </p>
            </div>
          </>
        )}
      </DataState>
      {reportError && <Notice>{reportError}</Notice>}
    </Screen>
  )
}
