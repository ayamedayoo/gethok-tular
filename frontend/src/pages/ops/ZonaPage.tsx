import { Link } from 'react-router'
import { useCallback, useState } from 'react'
import { ArrowRight, Check, X, MapPinned, PenLine, Undo2 } from 'lucide-react'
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

/** Luas kira-kira (km²) cincin luar, proyeksi datar; cukup untuk zona selebar beberapa km. */
function areaKm2(geometry: HazardZone['geometry']) {
  const ring = geometry.type === 'Polygon' ? geometry.coordinates[0] : geometry.coordinates[0][0]
  let sum = 0
  for (let i = 0; i < ring.length - 1; i++)
    sum += ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1]
  return Math.abs(sum / 2) * 111.32 * Math.cos((ring[0][1] * Math.PI) / 180) * 110.574
}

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
  const radius = draft?.radius_km
    ? `${draft.radius_km} km`
    : draft?.kind === 'manual' ? 'gambar manual' : 'geometri usulan'
  // Zona gambar: untuk sempadan sungai atau lembah yang tidak tercakup lingkaran radius.
  const [sketch, setSketch] = useState<[number, number][] | null>(null)
  const [code, setCode] = useState('')
  const [note, setNote] = useState('')
  const create = usePost<HazardZone>('/api/ops/zones')
  const codes = [...new Set(zones.map((z) => z.volcano_code))]
  const addPoint = useCallback((lat: number, lng: number) => {
    setSketch((s) => (s ? [...s, [+lng.toFixed(6), +lat.toFixed(6)]] : s))
  }, [])
  const startDrawing = () => {
    setCode(draft?.volcano_code ?? codes[0] ?? '')
    setNote('')
    create.reset()
    setSketch([])
  }
  const save = () => {
    if (!sketch || sketch.length < 3) return
    create.mutate(
      {
        volcano_code: code.toUpperCase(),
        geometry: { type: 'Polygon', coordinates: [[...sketch, sketch[0]]] },
        note: note.trim() || null,
      },
      {
        onSuccess: (result) => {
          setSelected(result.data.id)
          setSketch(null)
        },
      },
    )
  }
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
          <OperationalMap
            zones={zones}
            sketch={sketch ?? undefined}
            onPoint={sketch ? addPoint : undefined}
          />
          <Panel title={sketch ? 'Gambar zona kerja' : draft ? `Zona kerja · ${draft.volcano_code}` : 'Zona aktif'}>
            {sketch ? (
              <div>
                <p className="text-sm leading-relaxed">
                  Ketuk peta untuk menaruh titik sudut, misalnya mengikuti sempadan sungai yang tidak
                  tercakup lingkaran radius. Minimal tiga titik.
                </p>
                <label htmlFor="zone-code" className="mt-4">Kode gunung</label>
                <input
                  id="zone-code"
                  list="zone-codes"
                  maxLength={5}
                  value={code}
                  onChange={(e) => setCode(e.target.value.replace(/[^A-Za-z]/g, ''))}
                />
                <datalist id="zone-codes">
                  {codes.map((c) => <option key={c} value={c} />)}
                </datalist>
                <label htmlFor="zone-note" className="mt-4">Catatan</label>
                <input
                  id="zone-note"
                  maxLength={500}
                  value={note}
                  placeholder="Mis. sempadan Kali Gendol 300 m dari tepi"
                  onChange={(e) => setNote(e.target.value)}
                />
                <p className="road-meta">
                  {sketch.length} titik · draf tidak dipakai rute sebelum disetujui BPBD
                </p>
                <div className="mt-4 flex flex-wrap gap-3">
                  <button
                    className="btn"
                    disabled={sketch.length < 3 || !code || create.isPending}
                    onClick={save}
                  >
                    <Check aria-hidden="true" />
                    {create.isPending ? 'Menyimpan…' : 'Simpan draf'}
                  </button>
                  <button
                    className="btn-secondary"
                    disabled={!sketch.length}
                    onClick={() => setSketch(sketch.slice(0, -1))}
                  >
                    <Undo2 aria-hidden="true" />
                    Hapus titik terakhir
                  </button>
                  <button className="btn-secondary" onClick={() => setSketch(null)}>
                    <X aria-hidden="true" />
                    Batal
                  </button>
                </div>
                {create.error && <Notice>{create.error.message}</Notice>}
              </div>
            ) : <>
            {candidates.length > 1 && <div className="mb-4">
              <label htmlFor="zone-choice">Pilih zona kerja</label>
              <select id="zone-choice" value={draft?.id ?? ''} onChange={(e) => setSelected(e.target.value)}>
                {candidates.map((zone) => <option key={zone.id} value={zone.id}>
                  {zone.volcano_code} · {zone.radius_km ? zone.radius_km + ' km' : zone.kind === 'manual' ? 'gambar manual' : zone.kind} · {zone.status}
                </option>)}
              </select>
            </div>}
            {draft ? (
              <>
                <div className="zone-change">
                  <MapPinned aria-hidden="true" />
                  {draft.kind === 'manual' ? (
                    <div>
                      <span>Zona gambar manual</span>
                      <strong>
                        ±{areaKm2(draft.geometry).toLocaleString('id-ID', { maximumFractionDigits: 1 })} <small>km²</small>
                      </strong>
                    </div>
                  ) : (
                    <div>
                      <span>Perubahan zona kerja</span>
                      <strong>
                        {official?.radius_km ?? '—'} <ArrowRight aria-hidden="true" /> {draft.radius_km ?? '—'} <small>km</small>
                      </strong>
                    </div>
                  )}
                  <span className="pill">{draft.status}</span>
                </div>
                {draft.source_sentence && (
                  <blockquote className="my-4 rounded-2xl bg-berubah-muda p-4 text-sm leading-relaxed text-berubah-tua">
                    {draft.source_sentence}
                  </blockquote>
                )}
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
            {can('desa', 'bpbd') && (
              <button className="btn-secondary btn-sm mt-5" onClick={startDrawing}>
                <PenLine aria-hidden="true" />
                Gambar zona manual
              </button>
            )}
            </>}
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
