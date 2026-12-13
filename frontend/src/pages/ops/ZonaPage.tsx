import { Link } from 'react-router'
import { useState } from 'react'
import { ArrowRight, Check, X, MapPinned } from 'lucide-react'
import { useData, usePost } from '../../api/operations'
import type { HazardZone } from '../../api/types'
import { useAuth } from '../../auth/context'
import { OperationalMap } from '../../components/map/OperationalMap'
import {
  DataSource,
  DataState,
  Notice,
  Panel,
  Screen,
} from '../../components/Workspace'

export default function ZonaPage() {
  const q = useData<HazardZone[]>('/api/ops/zones')
  const { can } = useAuth()
  const [selected, setSelected] = useState('')
  const zones = q.data?.data ?? []
  const candidates = zones.filter((z) => z.kind !== 'official_rek' && z.status !== 'kedaluwarsa')
  const draft = candidates.find((z) => z.id === selected) ??
    candidates.find((z) => z.status === 'draf') ?? candidates[0]
  const official = zones.find((z) => z.kind === 'official_rek' && z.volcano_code === draft?.volcano_code)
  const approve = usePost(`/api/ops/zones/${draft?.id ?? ''}/approve`)
  const reject = usePost(`/api/ops/zones/${draft?.id ?? ''}/reject`)
  const impact = useData<{ new_dusun: number; new_households: number; shelters: { id: string; name: string }[] }>(
    `/api/ops/zones/${draft?.id ?? ''}/impact`, Boolean(draft && draft.status === 'draf'),
  )
  const radius = draft?.radius_km ? `${draft.radius_km} km` : 'geometri usulan'
  const act = (yes: boolean) => {
    if (!draft) return
    if (
      !window.confirm(
        yes
          ? `Setujui zona kerja ${radius}? Daftar keluarga terdampak dan rute akan memakai zona ini.`
          : `Tolak draf zona ${radius}?`,
      )
    )
      return
    ;(yes ? approve : reject).mutate({ confirm: true })
  }
  return (
    <Screen
      title="Zona bahaya"
      subtitle="Periksa sumber dan dampak sebelum menyetujui"
    >
      <DataState pending={q.isPending} error={q.error}>
        <div className="split">
          <OperationalMap zones={zones} />
          <Panel title={draft ? `Zona kerja · ${draft.volcano_code}` : 'Zona aktif'}>
            {candidates.length > 1 && <div className="mb-4">
              <label htmlFor="zone-choice">Pilih zona kerja</label>
              <select id="zone-choice" value={draft?.id ?? ''} onChange={(e) => setSelected(e.target.value)}>
                {candidates.map((zone) => <option key={zone.id} value={zone.id}>
                  {zone.volcano_code} · {zone.radius_km ? zone.radius_km + ' km' : zone.kind} · {zone.status}
                </option>)}
              </select>
            </div>}
            {draft ? (
              <>
                <div className="zone-change">
                  <MapPinned aria-hidden="true" />
                  <div>
                    <span>Perubahan zona kerja</span>
                    <strong>
                      {official?.radius_km ?? '—'} <ArrowRight aria-hidden="true" /> {draft.radius_km ?? '—'} <small>km</small>
                    </strong>
                  </div>
                  <span className="pill">{draft.status}</span>
                </div>
                <blockquote className="my-4 rounded-2xl bg-berubah-muda p-4 text-sm leading-relaxed text-berubah-tua">
                  {draft.source_sentence}
                </blockquote>
                <p className="text-xs text-batu">{draft.label}</p>
                {impact.data && <div className="my-5 grid grid-cols-2 gap-4">
                  <div>
                    <strong className="text-2xl">{impact.data.data.new_dusun}</strong>
                    <p className="text-sm text-batu">Dusun tambahan</p>
                  </div>
                  <div>
                    <strong className="text-2xl">{impact.data.data.new_households} KK</strong>
                    <p className="text-sm text-batu">Tambahan di zona</p>
                  </div>
                </div>}
                {impact.error && <Notice>{impact.error.message}</Notice>}
                {Boolean(impact.data?.data.shelters.length) && <Notice>
                  Ikut masuk zona: {impact.data?.data.shelters.map((s) => s.name).join(', ')}.
                  Periksa pemindahan penghuni sebelum pelaksanaan.
                </Notice>}
                {can('bpbd') && draft.status === 'draf' && (
                  <div className="mt-5 flex gap-3">
                    <button
                      className="btn"
                      disabled={approve.isPending || reject.isPending}
                      onClick={() => act(true)}
                    >
                      <Check aria-hidden="true" />
                      Setujui zona
                    </button>
                    <button
                      className="btn-secondary"
                      disabled={approve.isPending || reject.isPending}
                      onClick={() => act(false)}
                    >
                      <X aria-hidden="true" />
                      Tolak
                    </button>
                  </div>
                )}
                {(approve.error || reject.error) && (
                  <Notice>{(approve.error ?? reject.error)?.message}</Notice>
                )}
                {draft.status === 'disetujui' && (
                  <Link to="/ops/absen" className="btn mt-5">
                    Lihat absen evakuasi
                  </Link>
                )}
              </>
            ) : (
              <p>Belum ada zona kerja. Zona resmi yang tersedia tetap ditampilkan pada peta.</p>
            )}
            <DataSource
              attribution={q.data?.attribution}
              simulated={q.data?.simulated}
            />
          </Panel>
        </div>
      </DataState>
    </Screen>
  )
}
