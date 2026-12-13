import { useEffect, useRef, useState } from 'react'
import { BrowserQRCodeReader } from '@zxing/browser'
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
import { QrCode, UserRoundCheck } from 'lucide-react'

type Entry = {
  scenario_started_at?: string
  request_id: string
  household_code: string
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
  const [scanning, setScanning] = useState(false)
  const [sending, setSending] = useState(false)
  const video = useRef<HTMLVideoElement>(null)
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
  useEffect(() => {
    if (!scanning || !video.current) return
    let stop: (() => void) | undefined
    let alive = true
    const reader = new BrowserQRCodeReader()
    reader
      .decodeFromVideoDevice(
        undefined,
        video.current,
        (result, _error, controls) => {
          if (result) {
            setCode(result.getText().trim())
            controls.stop()
            setScanning(false)
          }
        },
      )
      .then((controls) => {
        if (!alive) controls.stop()
        else stop = () => controls.stop()
      })
      .catch(() => {
        setMessage(
          'Kamera tidak tersedia atau izin ditolak. Isi kode keluarga secara manual.',
        )
        setScanning(false)
      })
    return () => {
      alive = false
      stop?.()
    }
  }, [scanning])
  function persist(entries: Entry[]) {
    localStorage.setItem(KEY, JSON.stringify(entries))
    setQueue(entries)
  }
  async function submit(e: React.FormEvent) {
    e.preventDefault()
    const entry: Entry = {
      scenario_started_at: simulation.data?.data.started_at ?? undefined,
      request_id: crypto.randomUUID(),
      household_code: code.trim().toUpperCase(),
      shelter_id: shelter,
      searchable,
      composition,
    }
    if (offline) {
      persist([...queue, entry])
      setMessage(
        'Check-in disimpan di antrean perangkat. Progres diperbarui setelah terkirim.',
      )
      setCode('')
      return
    }
    try {
      await action.mutateAsync(entry)
      setMessage('Check-in tersimpan. Progres Absen evakuasi diperbarui.')
      setCode('')
    } catch {
      /* pesan dari mutation */
    }
  }
  async function sync() {
    setSending(true)
    const remaining = [...queue]
    try {
      while (remaining.length) {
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
      subtitle="Data keluarga sintetis untuk latihan"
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
              <div>
                <label htmlFor="family-code">Kode kartu keluarga</label>
                <input
                  id="family-code"
                  value={code}
                  required
                  maxLength={30}
                  onChange={(e) => setCode(e.target.value)}
                  placeholder="Kode pada kartu keluarga sintetis"
                />
                <p className="mt-1 text-xs text-batu">
                  Data anggota berasal dari kartu keluarga sintetis yang
                  terdaftar.
                </p>
              </div>
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setScanning((v) => !v)}
              >
                <QrCode aria-hidden="true" />
                {scanning ? 'Tutup kamera' : 'Pindai QR kartu keluarga'}
              </button>
              {scanning && (
                <video
                  ref={video}
                  className="w-full rounded-panel"
                  aria-label="Pemindai QR"
                />
              )}
              <fieldset>
                <legend className="mb-2 text-sm font-semibold">
                  Komposisi kebutuhan khusus
                </legend>
                <div className="grid grid-cols-2 gap-3">
                  {Object.entries(composition).map(([key, value]) => (
                    <div key={key}>
                      <label htmlFor={key} className="capitalize">
                        {key.replace('_', ' ')}
                      </label>
                      <input
                        type="number"
                        id={key}
                        value={value}
                        min={0}
                        max={20}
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
                  disabled={offline || sending}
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
