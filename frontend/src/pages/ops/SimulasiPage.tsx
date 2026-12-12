import { Link } from 'react-router'
import { useData, usePost } from '../../api/operations'
import { DataState, Notice, Panel, Screen } from '../../components/Workspace'

type Simulation = {
  enabled: boolean
  scenario: string | null
  started_at: string | null
}
export default function SimulasiPage() {
  const q = useData<Simulation>('/api/ops/simulation')
  const change = usePost<Simulation>('/api/ops/simulation')
  const enabled = q.data?.data.enabled ?? false
  function toggle() {
    if (
      !window.confirm(
        enabled
          ? 'Hentikan latihan dan bersihkan data simulasi?'
          : 'Aktifkan skenario latihan Merapi 5 ke 7 km? Seluruh layar akan diberi watermark simulasi.',
      )
    )
      return
    change.mutate({ enabled: !enabled, scenario: 'merapi_5_7', confirm: true })
  }
  return (
    <Screen title="Mode simulasi" subtitle="Latihan koordinasi evakuasi">
      <DataState pending={q.isPending} error={q.error}>
        <div className="max-w-3xl">
          <Panel
            title={enabled ? 'Latihan sedang aktif' : 'Pilih skenario latihan'}
          >
            <label htmlFor="scenario">Skenario</label>
            <select id="scenario" disabled={enabled} defaultValue="merapi_5_7">
              <option value="merapi_5_7">
                Merapi · perluasan radius 5 ke 7 km
              </option>
            </select>
            <p className="mt-4 text-batu">
              Rekomendasi baru, draf zona kerja, dan 420 keluarga contoh.
              Setelah zona disetujui, satu kedatangan contoh ditambahkan setiap
              45 detik.
            </p>
            <ol className="my-5 list-inside list-decimal space-y-3 text-sm">
              <li>Periksa dan setujui draf 7 km di Zona bahaya.</li>
              <li>Amati tambahan 160 KK di Absen evakuasi.</li>
              <li>Catat check-in di Posko atau laporan mengungsi mandiri.</li>
              <li>Cetak Laporan Pelaksanaan dari Absen evakuasi.</li>
            </ol>
            <button
              className="btn"
              disabled={change.isPending}
              onClick={toggle}
            >
              {change.isPending
                ? 'Memproses…'
                : enabled
                  ? 'Hentikan latihan'
                  : 'Aktifkan simulasi'}
            </button>
            {change.error && <Notice>{change.error.message}</Notice>}
          </Panel>
          {enabled && (
            <div className="mt-4 flex flex-wrap gap-3">
              <Link to="/ops/zona" className="btn-secondary">
                Periksa zona
              </Link>
              <Link to="/ops/absen" className="btn-secondary">
                Buka absen
              </Link>
            </div>
          )}
        </div>
      </DataState>
    </Screen>
  )
}
