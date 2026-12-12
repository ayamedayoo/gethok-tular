import { Link } from 'react-router'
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
  const approve = usePost('/api/ops/zones/zone-7/approve')
  const reject = usePost('/api/ops/zones/zone-7/reject')
  const zones = q.data?.data ?? []
  const draft = zones.find((z) => z.kind !== 'official_rek')
  const act = (yes: boolean) => {
    if (
      !window.confirm(
        yes
          ? 'Setujui zona kerja 7 km? Daftar keluarga terdampak dan rute akan memakai zona ini.'
          : 'Tolak draf zona 7 km?',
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
          <Panel title={draft ? 'Usulan zona kerja 7 km' : 'Zona contoh 5 km'}>
            {draft ? (
              <>
                <div className="zone-change">
                  <MapPinned aria-hidden="true" />
                  <div>
                    <span>Perluasan zona kerja</span>
                    <strong>
                      5 <ArrowRight aria-hidden="true" /> 7 <small>km</small>
                    </strong>
                  </div>
                  <span className="pill">{draft.status}</span>
                </div>
                <blockquote className="my-4 rounded-2xl bg-berubah-muda p-4 text-sm leading-relaxed text-berubah-tua">
                  {draft.source_sentence}
                </blockquote>
                <p className="text-xs text-batu">{draft.label}</p>
                <div className="my-5 grid grid-cols-2 gap-4">
                  <div>
                    <strong className="text-2xl">3</strong>
                    <p className="text-sm text-batu">Dusun tambahan</p>
                  </div>
                  <div>
                    <strong className="text-2xl">160 KK</strong>
                    <p className="text-sm text-batu">Tambahan di zona</p>
                  </div>
                </div>
                <Notice>
                  Barak Glagaharjo masuk zona usulan. Data dampak berasal dari
                  skenario latihan Gethok Tular.
                </Notice>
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
              <p>Aktifkan skenario Merapi untuk meninjau draf zona tambahan.</p>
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
