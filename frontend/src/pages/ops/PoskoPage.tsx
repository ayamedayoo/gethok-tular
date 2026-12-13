import { useEffect, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useData, usePost } from '../../api/operations'
import { api } from '../../api/client'
import type { Checkin, Envelope, Shelter } from '../../api/types'
import {
  DataState,
  Notice,
  Occupancy,
  Panel,
  Screen,
} from '../../components/Workspace'
import { formatWaktu } from '../../lib/time'
import { ShelterLoad } from '../../components/Workspace'
import { QrCode, UserRoundCheck, PenLine } from 'lucide-react'
import { QrScanner } from '../../components/QrScanner'
import { householdQr } from '../../lib/qr'

type Entry = {
  scenario_started_at?: string
  request_id: string
  household_code?: string
  head_name?: string
  people?: number
  shelter_id: string
  searchable: boolean
  composition: Record<string, number>
}
const KEY = 'gethok-tular:checkin-queue'
function readQueue(): Entry[] {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? '[]')
  } catch {
    return []
  }
}
function ExitButton({ c }: { c: Checkin }) {
  const action = usePost(`/api/ops/checkins/${c.id}/checkout`)
  return (
    <>
      <button
        className="btn-secondary text-xs"
        disabled={action.isPending}
        onClick={() => {
          if (
            window.confirm(
              'Catat keluarga keluar dari pengungsian? Status aman akan diperbarui.',
            )
          )
            action.mutate({})
        }}
      >
        Check-out
      </button>
      {action.error && <Notice>{action.error.message}</Notice>}
    </>
  )
}
export default function PoskoPage() {
  const simulation = useData<{ started_at: string | null }>(
    '/api/public/sim/state',
  )
  const shelters = useData<Shelter[]>('/api/public/shelters')
  const checkins = useData<Checkin[]>('/api/ops/checkins')
  const action = usePost<Checkin>('/api/ops/checkins')
  const [selection, setShelter] = useState('')
  const available = shelters.data?.data.filter((s) => !s.in_zone) ?? []
  const shelter = available.find((s) => s.id === selection)?.id ??
    available.find((s) => s.id === 'wukirsari')?.id ?? available[0]?.id ?? ''
  const [mode, setMode] = useState<'code' | 'manual'>('code')
  const [headName, setHeadName] = useState('')
  const [people, setPeople] = useState(1)
  const [code, setCode] = useState('')
  const [searchable, setSearchable] = useState(false)
  const [composition, setComposition] = useState({
    balita: 0,
    lansia: 0,
    ibu_hamil: 0,
    disabilitas: 0,
  })
  const [queue, setQueue] = useState<Entry[]>(readQueue)
  const [offline, setOffline] = useState(!navigator.onLine)
  const [message, setMessage] = useState('')
  const [sending, setSending] = useState(false)
  const qc = useQueryClient()
  useEffect(() => {
    const online = () => setOffline(!navigator.onLine)
    window.addEventListener('online', online)
    window.addEventListener('offline', online)
    return () => {
      window.removeEventListener('online', online)
      window.removeEventListener('offline', online)
    }
  }, [])
  function persist(entries: Entry[]) {
    try {
      localStorage.setItem(KEY, JSON.stringify(entries))
      setQueue(entries)
      return true
    } catch {
      setMessage('Penyimpanan perangkat tidak tersedia. Check-in belum disimpan; coba saat terhubung.')
      return false
    }
  }
  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setMessage('')
    if (mode === 'manual' && (!headName.trim() || !Number.isInteger(people) || people < 1 || people > 30 || Object.values(composition).reduce((a, b) => a + b, 0) > people)) {
      setMessage('Isi nama dan 1–30 anggota. Jumlah kebutuhan khusus tidak boleh melebihi anggota keluarga.')
      return
    }
    const entry: Entry = {
      scenario_started_at: simulation.data?.data.started_at ?? undefined,
      request_id: crypto.randomUUID(),
      ...(mode === 'code' ? { household_code: code.trim().toUpperCase() } : { head_name: headName.trim(), people }),
      shelter_id: shelter,
      searchable,
      composition,
    }
    if (offline) {
      if (!persist([...queue, entry])) return
      setMessage(
        'Check-in disimpan di antrean perangkat. Progres diperbarui setelah terkirim.',
      )
      setCode('')
      setHeadName('')
      setComposition({ balita: 0, lansia: 0, ibu_hamil: 0, disabilitas: 0 })
      return
    }
    try {
      await action.mutateAsync(entry)
      setMessage(mode === 'manual' ? 'Kedatangan manual tersimpan. Okupansi pengungsian diperbarui.' : 'Check-in tersimpan. Progres Absen evakuasi diperbarui.')
      setCode('')
      setHeadName('')
      setComposition({ balita: 0, lansia: 0, ibu_hamil: 0, disabilitas: 0 })
    } catch {
      /* pesan dari mutation */
    }
  }
  async function sync() {
    setSending(true)
    const remaining = [...queue]
    try {
      while (remaining.length) {
        if ((remaining[0].scenario_started_at ?? null) !== (simulation.data?.data.started_at ?? null)) {
          throw new Error('Antrean berasal dari sesi berbeda. Periksa catatan sebelum menghapus antrean lama.')
        }
        await api.post<Envelope<Checkin>>('/api/ops/checkins', remaining[0])
        remaining.shift()
        persist([...remaining])
      }
      setMessage('Antrean berhasil dikirim.')
      await qc.invalidateQueries()
    } catch (error) {
      setMessage((error as Error).message)
    } finally {
      setSending(false)
    }
  }
  const current = shelters.data?.data.find((s) => s.id === shelter)
  return (
    <Screen
      title="Posko pengungsian"
      subtitle="Pencatatan kedatangan dan okupansi pengungsian"
    >
      <DataState pending={shelters.isPending} error={shelters.error}>
        <div className="split">
          <Panel title="Catat kedatangan">
            <form onSubmit={submit} className="space-y-4">
              <div>
                <label htmlFor="shelter">Pengungsian</label>
                <select
                  id="shelter"
                  value={shelter}
                  onChange={(e) => setShelter(e.target.value)}
                >
                  {shelters.data?.data
                    .filter((s) => !s.in_zone)
                    .map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                </select>
              </div>
              {current && (
                <Occupancy
                  occupied={current.occupied}
                  capacity={current.capacity}
                />
              )}
              {current && current.occupied / current.capacity > 0.9 && (
                <Notice>
                  Pengungsian padat. Pilih{' '}
                  {shelters.data?.data.find(
                    (s) => !s.in_zone && s.occupied / s.capacity < 0.7,
                  )?.name ?? 'pengungsian lain yang masih longgar'}
                  .
                </Notice>
              )}
              <fieldset className="entry-method">
                <legend>Cara mencatat kedatangan</legend>
                <div className="method-options">
                  {([{ id: 'code', label: 'Pakai kode / QR', Icon: QrCode }, { id: 'manual', label: 'Tanpa kode', Icon: PenLine }] as const).map(({ id, label, Icon }) =>
                    <label key={id} className={mode === id ? 'selected' : ''}>
                      <input className="sr-only" type="radio" name="entry-method" value={id} checked={mode === id}
                        onChange={() => { setMode(id); action.reset(); setMessage('') }} />
                      <Icon aria-hidden="true" /><span>{label}</span>
                    </label>,
                  )}
                </div>
              </fieldset>
              {mode === 'code' ? <>
                <div>
                  <label htmlFor="family-code">Kode kartu keluarga</label>
                  <input id="family-code" value={code} required maxLength={20} pattern="[A-Za-z0-9\-]+"
                    onChange={(e) => setCode(e.target.value)} placeholder="Contoh GT-2-081" autoComplete="off" />
                </div>
                <QrScanner label="Pindai QR kartu keluarga" onScan={(raw) => {
                  const value = householdQr(raw)
                  if (value) { setCode(value); setMessage('Kode keluarga terbaca. Periksa pengungsian dan komposisi sebelum mencatat.') }
                  else setMessage('QR bukan kode keluarga yang valid. Isi kode secara manual.')
                }} />
              </> : <div className="manual-entry">
                <div>
                  <label htmlFor="head-name">Nama kepala keluarga</label>
                  <input id="head-name" required maxLength={120} value={headName} onChange={(e) => setHeadName(e.target.value)} autoComplete="off" placeholder="Nama sesuai keterangan keluarga" />
                </div>
                <div>
                  <label htmlFor="family-people">Jumlah anggota keluarga</label>
                  <input id="family-people" type="number" inputMode="numeric" min={1} max={30} step={1} required value={people}
                    onChange={(e) => setPeople(Number(e.target.value))} />
                </div>
                <p className="field-hint">Menambah okupansi pengungsian. Progres KK terdaftar tetap memakai kode keluarga.</p>
              </div>}
              <fieldset>
                <legend className="mb-2 text-sm font-semibold">
                  Komposisi kebutuhan khusus
                </legend>
                <div className="grid grid-cols-2 gap-3">
                  {Object.entries(composition).map(([key, value]) => (
                    <div key={key}>
                      <label htmlFor={key} className="capitalize">
                        {key.charAt(0).toUpperCase() + key.slice(1).replace('_', ' ')}
                      </label>
                      <input
                        type="number"
                        id={key}
                        value={value}
                        min={0}
                        max={mode === 'manual' ? people : 30}
                        onChange={(e) =>
                          setComposition((c) => ({
                            ...c,
                            [key]: Number(e.target.value),
                          }))
                        }
                      />
                    </div>
                  ))}
                </div>
              </fieldset>
              <label className="flex items-start gap-3">
                <input
                  type="checkbox"
                  checked={searchable}
                  onChange={(e) => setSearchable(e.target.checked)}
                />
                Izinkan keluarga mencari lokasi pengungsian saya.
              </label>
              <button className="btn w-full" disabled={action.isPending || !shelter}>
                <UserRoundCheck aria-hidden="true" />
                {offline ? 'Simpan ke antrean perangkat' : 'Catat check-in'}
              </button>
            </form>
            {action.error && <Notice>{action.error.message}</Notice>}
            {message && (
              <p role="status" className="mt-4 text-sm">
                {message}
              </p>
            )}
            {queue.length > 0 && (
              <Notice>
                {queue.length} check-in menunggu koneksi.{' '}
                <button
                  className="underline"
                  disabled={offline || sending || !simulation.data}
                  onClick={sync}
                >
                  Kirim antrean
                </button>{' '}
                <button
                  className="underline"
                  onClick={() => {
                    if (window.confirm('Hapus antrean pada perangkat ini?'))
                      persist([])
                  }}
                >
                  Hapus antrean
                </button>
              </Notice>
            )}
          </Panel>
          <div className="space-y-5">
            <Panel title="Okupansi pengungsian">
              {shelters.data?.data.map((s) => (
                <ShelterLoad
                  key={s.id}
                  name={s.name}
                  occupied={s.occupied}
                  capacity={s.capacity}
                  inZone={s.in_zone}
                />
              ))}
              <p className="mt-3 text-xs text-batu">
                Okupansi dihitung Gethok Tular dari data check-in.
              </p>
            </Panel>
            <Panel title="Check-in terakhir">
              <DataState pending={checkins.isPending} error={checkins.error}>
                {checkins.data?.data.length === 0 && (
                  <p className="text-sm text-batu">
                    Belum ada kedatangan baru.
                  </p>
                )}
                {checkins.data?.data.map((c) => (
                  <div key={c.id} className="border-b border-garis py-3">
                    <strong>{c.head_name}</strong>
                    <p className="my-2 text-xs text-batu">
                      {c.people} jiwa · {formatWaktu(c.checked_in_at)}
                    </p>
                    {c.checked_out_at ? (
                      <span className="pill">Sudah keluar</span>
                    ) : (
                      <ExitButton c={c} />
                    )}
                  </div>
                ))}
              </DataState>
            </Panel>
          </div>
        </div>
      </DataState>
    </Screen>
  )
}
