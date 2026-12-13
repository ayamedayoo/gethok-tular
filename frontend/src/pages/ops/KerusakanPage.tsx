import { useCallback, useEffect, useMemo, useState } from 'react'
import { Camera, Check, ImageOff, LocateFixed, Send } from 'lucide-react'
import { api } from '../../api/client'
import { useData, usePost, usePostTo } from '../../api/operations'
import type { DamageCategory, DamageReport, HazardZone } from '../../api/types'
import { useAuth } from '../../auth/context'
import { OperationalMap, type MapPoint } from '../../components/map/OperationalMap'
import { DataState, Notice, Panel, Screen } from '../../components/Workspace'
import { formatRelatif } from '../../lib/time'

const CATEGORIES: { value: DamageCategory; label: string }[] = [
  { value: 'ringan', label: 'Ringan' },
  { value: 'sedang', label: 'Sedang' },
  { value: 'berat', label: 'Berat' },
]

/** Foto petugas butuh token; di mode contoh foto disimpan langsung sebagai data URL. */
function Photo({ url, alt }: { url: string; alt: string }) {
  const [src, setSrc] = useState(url.startsWith('data:') ? url : '')
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    if (url.startsWith('data:')) return
    let revoke = ''
    api
      .image(url)
      .then((u) => {
        revoke = u
        setSrc(u)
      })
      .catch(() => setFailed(true))
    return () => {
      if (revoke) URL.revokeObjectURL(revoke)
    }
  }, [url])
  if (failed)
    return (
      <span className="damage-photo damage-photo-empty">
        <ImageOff aria-hidden="true" />
      </span>
    )
  return src ? <img className="damage-photo" src={src} alt={alt} /> : <span className="damage-photo" />
}

export default function KerusakanPage() {
  const { user, can } = useAuth()
  const list = useData<DamageReport[]>('/api/ops/damage', true, 15_000)
  const zones = useData<HazardZone[]>('/api/ops/zones')
  const create = usePost<DamageReport>('/api/ops/damage')
  const verify = usePostTo<DamageReport>()
  const [file, setFile] = useState<File | null>(null)
  const [pick, setPick] = useState<{ lat: number; lng: number } | null>(null)
  const [note, setNote] = useState('')
  const [locating, setLocating] = useState(false)
  const onPoint = useCallback((lat: number, lng: number) => setPick({ lat, lng }), [])
  const region = user?.region_scope.find((r) => /^\d{7}$/.test(r)) ?? '3404070'

  const preview = useMemo(() => (file ? URL.createObjectURL(file) : ''), [file])
  useEffect(() => () => {
    if (preview) URL.revokeObjectURL(preview)
  }, [preview])

  const rows = useMemo(() => list.data?.data ?? [], [list.data])
  const points = useMemo<MapPoint[]>(
    () => [
      ...rows.map((r) => ({
        name: r.verified_category ? `Rusak ${r.verified_category}` : 'Draf',
        lat: r.lat,
        lng: r.lng,
        kind: 'report' as const,
      })),
      ...(pick ? [{ name: 'Lokasi foto', lat: pick.lat, lng: pick.lng, kind: 'location' as const }] : []),
    ],
    [rows, pick],
  )

  function locate() {
    if (!navigator.geolocation) return
    setLocating(true)
    navigator.geolocation.getCurrentPosition(
      (p) => {
        setPick({ lat: p.coords.latitude, lng: p.coords.longitude })
        setLocating(false)
      },
      () => setLocating(false),
      { enableHighAccuracy: true, timeout: 10_000 },
    )
  }

  function submit(e: React.FormEvent) {
    e.preventDefault()
    if (!file || !pick) return
    const form = new FormData()
    form.append('photo', file)
    form.append('lat', pick.lat.toFixed(6))
    form.append('lng', pick.lng.toFixed(6))
    form.append('region_id', region)
    if (note.trim()) form.append('note', note.trim())
    create.mutate(form, {
      onSuccess: () => {
        setFile(null)
        setPick(null)
        setNote('')
      },
    })
  }

  function decide(r: DamageReport, category: DamageCategory) {
    if (!window.confirm(`Tetapkan kerusakan ${category}? Kategori ini dipakai untuk pendataan bantuan.`)) return
    verify.mutate({ path: `/api/ops/damage/${r.id}/verify`, body: { category, confirm: true } })
  }

  return (
    <Screen title="Laporan kerusakan" subtitle="Foto dari lapangan, kategori diputuskan petugas">
      <div className="split">
        <div className="location-map">
          <OperationalMap zones={zones.data?.data ?? []} points={points} onPoint={onPoint} />
          <p className="calc-label mt-3">Klik peta untuk menandai lokasi foto bila GPS tidak tersedia.</p>
        </div>

        <div className="grid gap-[22px]">
          <Panel title="Kirim laporan">
            <form onSubmit={submit}>
              <label className="damage-drop" htmlFor="damage-photo">
                {preview ? (
                  <img src={preview} alt="Pratinjau foto kerusakan" />
                ) : (
                  <>
                    <Camera aria-hidden="true" />
                    <span>Ambil atau pilih foto</span>
                  </>
                )}
              </label>
              <input
                id="damage-photo"
                className="damage-file"
                type="file"
                accept="image/jpeg,image/png"
                capture="environment"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              />
              <div className="mt-4 flex flex-wrap items-center gap-3">
                <button type="button" className="btn-secondary btn-sm" onClick={locate} disabled={locating}>
                  <LocateFixed aria-hidden="true" />
                  {locating ? 'Mencari lokasi…' : 'Lokasi HP'}
                </button>
                <span className="road-meta mt-0">
                  {pick ? `${pick.lat.toFixed(5)}, ${pick.lng.toFixed(5)}` : 'Belum ada lokasi'}
                </span>
              </div>
              <label htmlFor="damage-note" className="mt-4">Keterangan</label>
              <input
                id="damage-note"
                maxLength={500}
                value={note}
                placeholder="Mis. atap rumah runtuh tertimpa abu"
                onChange={(e) => setNote(e.target.value)}
              />
              <button className="btn mt-4 w-full" disabled={!file || !pick || create.isPending}>
                <Send aria-hidden="true" />
                {create.isPending ? 'Mengirim…' : 'Kirim laporan'}
              </button>
              {create.error && <Notice>{create.error.message}</Notice>}
            </form>
          </Panel>

          <Panel title="Menunggu keputusan">
            <DataState pending={list.isPending} error={list.error}>
              {rows.length ? (
                <div className="node-list">
                  {rows.map((r) => (
                    <article className="damage-card" key={r.id}>
                      <Photo url={r.photo_url} alt={r.note ?? 'Foto kerusakan'} />
                      <div className="min-w-0 flex-1">
                        <p className="road-meta mt-0">{formatRelatif(r.created_at)}</p>
                        {r.note && <strong className="mt-1 block">{r.note}</strong>}
                        {r.status === 'terverifikasi' ? (
                          <p className="damage-final">
                            <Check aria-hidden="true" />
                            Kerusakan {r.verified_category}
                          </p>
                        ) : (
                          <>
                            {r.suggestion && (
                              <div className="damage-scores" aria-label={`Saran kategori (${r.suggestion_label})`}>
                                {CATEGORIES.map((c) => {
                                  const v = Math.round(100 * (r.suggestion?.[c.value] ?? 0))
                                  return (
                                    <div key={c.value} className={r.suggested_category === c.value ? 'is-top' : ''}>
                                      <span>{c.label}</span>
                                      <i>
                                        <b style={{ width: `${v}%` }} />
                                      </i>
                                      <small>{v}%</small>
                                    </div>
                                  )
                                })}
                                <p>Saran otomatis, {r.suggestion_label}.</p>
                              </div>
                            )}
                            {can('desa', 'bpbd') && (
                              <div className="mt-3 flex flex-wrap gap-2">
                                {CATEGORIES.map((c) => (
                                  <button
                                    key={c.value}
                                    className={r.suggested_category === c.value ? 'btn btn-sm' : 'btn-secondary btn-sm'}
                                    disabled={verify.isPending}
                                    onClick={() => decide(r, c.value)}
                                  >
                                    {c.label}
                                  </button>
                                ))}
                              </div>
                            )}
                          </>
                        )}
                      </div>
                    </article>
                  ))}
                </div>
              ) : (
                <p className="road-meta">Belum ada laporan kerusakan.</p>
              )}
              {verify.error && <Notice>{verify.error.message}</Notice>}
            </DataState>
          </Panel>
        </div>
      </div>
    </Screen>
  )
}
