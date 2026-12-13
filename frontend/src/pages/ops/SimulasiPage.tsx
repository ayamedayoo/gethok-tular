import { useState } from 'react'
import { Link } from 'react-router'
import { useData, usePost } from '../../api/operations'
import { API_MODE } from '../../api/config'
import { DataState, Notice, Panel, Screen } from '../../components/Workspace'

type Scenario = { name: string; title: string; events?: number }
type Simulation = {
  enabled: boolean
  scenario: string | null
  started_at: string | null
  scenarios?: Scenario[]
}
const EXAMPLE: Scenario = {
  name: 'merapi_5_7',
  title: 'Merapi · perluasan radius 5 ke 7 km',
}

export default function SimulasiPage() {
  const q = useData<Simulation>('/api/ops/simulation')
  const change = usePost<Simulation>('/api/ops/simulation')
  const [selection, setSelection] = useState('')
  const enabled = q.data?.data.enabled ?? false
  const scenarios =
    API_MODE === 'mock' ? [EXAMPLE] : (q.data?.data.scenarios ?? [])
  const selected =
    selection || q.data?.data.scenario || scenarios[0]?.name || ''
  const title = scenarios.find((s) => s.name === selected)?.title ?? selected
  function toggle() {
    if (
      !window.confirm(
        enabled
          ? 'Hentikan latihan?'
          : `Aktifkan latihan ${title}? Seluruh layar akan diberi watermark simulasi.`,
      )
    )
      return
    change.mutate({
      enabled: !enabled,
      scenario: enabled ? null : selected,
      confirm: true,
    })
  }
  return (
    <Screen title="Mode simulasi" subtitle="Latihan koordinasi evakuasi">
      <DataState pending={q.isPending} error={q.error}>
        <div className="max-w-3xl">
          <Panel
            title={enabled ? 'Latihan sedang aktif' : 'Pilih skenario latihan'}
          >
            <label htmlFor="scenario">Skenario</label>
            <select
              id="scenario"
              disabled={enabled}
              value={selected}
              onChange={(e) => setSelection(e.target.value)}
            >
              {scenarios.map((s) => (
                <option key={s.name} value={s.name}>
                  {s.title}
                </option>
              ))}
            </select>
            {API_MODE === 'mock' && (
              <div className="scenario-steps">
                <span>
                  01<span>Setujui zona</span>
                </span>
                <span>
                  02<span>Pantau absen</span>
                </span>
                <span>
                  03<span>Catat di posko</span>
                </span>
                <span>
                  04<span>Cetak laporan</span>
                </span>
              </div>
            )}
            <button
              className="btn mt-5"
              disabled={change.isPending || (!enabled && !selected)}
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
