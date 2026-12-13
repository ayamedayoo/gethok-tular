import { useQuery } from '@tanstack/react-query'
import { ArrowDownToLine, ArrowLeft, ArrowRight, Check, Clock3, FlaskConical, LocateFixed, MapPin, RotateCw, ShieldCheck, Tent, Users, type LucideIcon } from 'lucide-react'
import { useCallback, useState } from 'react'
import { Link } from 'react-router'
import { api, ApiError } from '../../api/client'
import type { DusunProgress, Envelope, EvacProgress } from '../../api/types'
import { useAuth } from '../../auth/context'
import { NumberIcon } from '../../components/NumberIcon'
import { SourceBadge } from '../../components/SourceBadge'
import { formatJam, formatWaktu } from '../../lib/time'
import { useMediaQuery } from '../../lib/useMediaQuery'
import { EvacuationMap } from './EvacuationMap'
import { dusunKey, percentage } from './evacuation'

const FORMAT = new Intl.NumberFormat('id-ID')
const number = (value: number) => FORMAT.format(value)

export default function AbsenPage() {
  const { user, can } = useAuth()
  const allowed = can('bpbd', 'desa')
  const compact = !useMediaQuery('(min-width: 1024px)')
  const query = useQuery({
    queryKey: ['evac-progress', user?.id],
    queryFn: () => api.get<Envelope<EvacProgress | null>>('/api/ops/evac-progress'),
    enabled: allowed,
    retry: false,
    refetchInterval: ({ state }) => state.data?.data && !state.data.data.episode.simulated ? 5000 : false,
  })
  const [selected, setSelected] = useState<string | null>(null)
  const select = useCallback((key: string) => setSelected(key), [])
  const progress = query.data?.data
  const simulated = Boolean(progress?.episode.simulated || query.data?.simulated)
  const missing = query.error instanceof ApiError && query.error.status === 404

  return (
    <div className="mx-auto max-w-[1310px] px-4 py-5 sm:px-6 lg:px-8 lg:py-8">
      <Link to="/ops" className="inline-flex min-h-9 items-center gap-1.5 rounded-kontrol text-sm font-bold text-nila hover:underline">
        <ArrowLeft className="size-4" aria-hidden="true" />
        Ringkasan petugas
      </Link>
      <div className="mt-2 flex flex-wrap items-end justify-between gap-x-4 gap-y-3">
        <h1 className="text-[clamp(2rem,5vw,3.4rem)] leading-none font-bold tracking-[-0.057em]">Absen Evakuasi</h1>
        {simulated && (
          <span className="inline-flex min-h-8 items-center gap-1.5 rounded-kontrol border border-sim/25 bg-sim-muda px-2.5 text-[11px] font-bold tracking-wide text-sim">
            <FlaskConical className="size-3.5" aria-hidden="true" /> SIMULASI · DATA LATIHAN
          </span>
        )}
        {progress && !simulated && query.dataUpdatedAt > 0 && (
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-batu">
            <Clock3 className="size-4" aria-hidden="true" />Disinkronkan {formatJam(new Date(query.dataUpdatedAt).toISOString())}
          </span>
        )}
      </div>

      {progress ? (
        <>
          <div className="mt-6 grid items-stretch gap-3 xl:grid-cols-[minmax(370px,0.95fr)_minmax(0,1.15fr)] xl:gap-4">
            <div className="grid gap-3">
              <EvacSummary progress={progress} />
              <Milestones progress={progress} />
            </div>
            <EvacuationMap progress={progress} selected={selected} onSelect={select} compact={compact} />
          </div>

          <div className="mt-5 grid items-start gap-4 xl:grid-cols-2">
            <DusunList areas={progress.dusun.filter((area) => area.is_new)} selected={selected} onSelect={select} isNew />
            <DusunList areas={progress.dusun.filter((area) => !area.is_new)} selected={selected} onSelect={select} />
          </div>

          {progress.shelters_in_zone.length > 0 && (
            <section className="mt-5 rounded-panel border border-level-4/25 border-l-4 border-l-level-4 bg-level-4-muda p-4 sm:p-5">
              <h2 className="flex items-center gap-2 font-extrabold text-[#871d20]">
                <Tent className="size-5 shrink-0" aria-hidden="true" />Posko di dalam zona
              </h2>
              <ul className="mt-2 divide-y divide-level-4/20 text-sm">
                {progress.shelters_in_zone.map((shelter) => (
                  <li key={shelter.id} className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 py-2">
                    <span className="font-bold">{shelter.name}</span>
                    <span className="font-semibold text-[#871d20]">
                      {shelter.emptied_at ? `Dikosongkan ${formatJam(shelter.emptied_at)}` : `Harus dikosongkan · ${number(shelter.occupants)} penghuni`}
                    </span>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {query.isRefetchError && <p role="status" className="mt-5 rounded-kontrol bg-basi-muda p-3 text-sm text-basi">Pembaruan gagal. Tampilan memakai hasil sinkronisasi terakhir.</p>}
          <div className="mt-5 flex flex-wrap items-center justify-between gap-4">
            <p className="text-xs font-medium text-batu">Progres dihitung dari check-in dan laporan petugas.</p>
            {can('bpbd') && <ReportDownload key={progress.episode.id} episodeId={progress.episode.id} />}
          </div>
          <SourceBadge className="mt-4" attribution={query.data?.attribution} issuedAt={progress.episode.source_issued_at} simulated={simulated} />
        </>
      ) : (
        <div className="mt-6 rounded-panel border border-garis bg-kertas p-5 sm:p-7">
          <ShieldCheck className="mb-3 size-7 text-nila" aria-hidden="true" />
          {allowed && query.isPending ? (
            <p role="status" className="text-sm font-semibold">Memuat data absensi…</p>
          ) : (
            <p role={query.isError && !missing ? 'alert' : 'status'} className="text-sm font-semibold">
              {!allowed ? 'Absensi tersedia untuk petugas desa, BPBD, dan admin.'
                : missing || !query.isError ? 'Belum ada data absensi yang bisa ditampilkan.'
                : 'Data absensi belum bisa dimuat.'}
            </p>
          )}
          {query.isError && !missing && (
            <button type="button" onClick={() => query.refetch()} className="mt-3 inline-flex min-h-10 items-center gap-2 rounded-kontrol bg-nila px-3 text-sm font-bold text-white hover:bg-nila-tua">
              <RotateCw className="size-4" aria-hidden="true" />
              Coba lagi
            </button>
          )}
        </div>
      )}
    </div>
  )
}

function EvacSummary({ progress }: { progress: EvacProgress }) {
  const { episode, totals } = progress
  const percent = percentage(totals.safe_households, totals.households)

  return (
    <section aria-label="Ringkasan evakuasi" className="rounded-panel border border-garis bg-kertas">
      <div className="rounded-t-[7px] bg-basal p-4 text-white sm:px-5">
        <div className="flex flex-wrap items-center justify-between gap-1.5">
          <h2 className="flex items-center gap-2 text-[19px] font-bold tracking-[-0.025em]"><MapPin className="size-4 text-mint" aria-hidden="true" />{episode.volcano_name}</h2>
          <p className="tabular flex items-center gap-1.5 text-xs font-medium text-white/80">
            <Clock3 className="size-3.5" aria-hidden="true" /><span>Mulai {formatWaktu(episode.started_at)}</span>
          </p>
        </div>
        <div className="mt-4 grid grid-cols-2 items-start gap-3 border-t border-white/20 pt-3.5 sm:gap-5">
          <div className="border-r border-white/20 pr-3">
            <p className="flex items-center gap-1.5 text-xs font-medium text-white/80"><ShieldCheck className="size-4 shrink-0 text-mint" aria-hidden="true" /> KK aman</p>
            <strong className="tabular mt-1 block text-[clamp(2.75rem,6vw,4.25rem)] leading-none font-bold tracking-[-0.07em] text-mint">{percent}%</strong>
            <p className="tabular mt-1 text-xs font-medium text-white/80">{number(totals.safe_households)} / {number(totals.households)} KK</p>
          </div>
          <div>
            <p className="flex items-center gap-1.5 text-xs font-medium text-white/80"><LocateFixed className="size-4 shrink-0 text-[#ffca94]" aria-hidden="true" /> Radius bahaya</p>
            <p className="tabular mt-2 flex flex-wrap items-center gap-1.5 text-[clamp(1.25rem,2.7vw,1.75rem)] leading-none font-semibold tracking-[-0.045em]">
              {episode.previous_zone_label && (
                <><span className="text-white/75">{episode.previous_zone_label}</span><ArrowRight className="size-4 shrink-0 text-white/75" aria-label="menjadi" /></>
              )}
              <span className="text-[#ffca94]">{episode.zone_label}</span>
            </p>
          </div>
        </div>
        <div className="gt-evac-meter relative mt-4 h-2.5 overflow-hidden bg-white/20" aria-hidden="true">
          <div className="h-full bg-mint" style={{ width: `${percent}%` }} />
        </div>
      </div>
      <div className="grid grid-cols-3 divide-x divide-garis">
        <SummaryMetric icon={Users} value={totals.people} label="Warga di zona" />
        <SummaryMetric icon={LocateFixed} value={totals.dusun} label="Dusun terdata" />
        <SummaryMetric icon={ShieldCheck} value={totals.vulnerable} label="Warga rentan" />
      </div>
    </section>
  )
}

function SummaryMetric({ icon: Icon, value, label }: { icon: LucideIcon; value: number; label: string }) {
  return (
    <div className="px-2.5 py-3 sm:px-3.5">
      <div className="flex flex-wrap items-center gap-1 sm:gap-2"><Icon className="size-4 shrink-0 text-nila" aria-hidden="true" /><strong className="tabular text-lg leading-tight font-bold tracking-[-0.04em] sm:text-xl">{number(value)}</strong></div>
      <div className="mt-1 text-[10px] font-medium text-batu sm:text-xs">{label}</div>
    </div>
  )
}

function Milestones({ progress }: { progress: EvacProgress }) {
  const steps = [{ number: 1, target: 0 }, { number: 2, target: 50 }, { number: 3, target: 90 }, { number: 4, target: 100 }] as const
  return (
    <section aria-labelledby="judul-tahapan" className="rounded-panel border border-garis bg-kertas p-3 sm:p-4">
      <h2 id="judul-tahapan" className="flex items-center gap-2 text-sm font-extrabold">
        <Clock3 className="size-4 text-nila" aria-hidden="true" />Tahapan evakuasi
      </h2>
      <ol className="mt-2.5 grid grid-cols-4 gap-1.5 text-center sm:gap-2">
        {steps.map(({ number, target }) => {
          const completed = target === 0 ? progress.episode.started_at : progress.timeline.find((item) => item.percent >= target)?.at
          return (
            <li key={target} className={`grid content-start justify-items-center gap-0.5 rounded-kontrol border-t-2 px-0.5 py-1.5 ${completed ? 'border-nila bg-nila-muda text-nila-tua' : 'border-garis-kuat bg-abu text-batu'}`}>
              <NumberIcon value={number} className="size-6" />
              <span className="tabular text-xs font-bold">{target === 0 ? 'Mulai' : `${target}%`}</span>
              <span className="tabular text-[10px] font-medium sm:text-[11px]">{completed ? formatJam(completed) : 'Belum'}</span>
            </li>
          )
        })}
      </ol>
    </section>
  )
}

function DusunList({ areas, selected, onSelect, isNew = false }: {
  areas: DusunProgress[]
  selected: string | null
  onSelect: (key: string) => void
  isNew?: boolean
}) {
  if (!areas.length && !isNew) return null

  return (
    <section className="rounded-panel border border-garis bg-kertas">
      <h2 className={`flex items-center gap-2.5 rounded-t-[7px] border-b px-3.5 py-3 font-bold sm:px-4 ${isNew ? 'border-level-3/30 bg-level-3-muda text-level-3-teks' : 'border-garis bg-abu-2'}`}>
        {isNew ? <LocateFixed className="size-5 text-[#9d450e]" aria-hidden="true" /> : <MapPin className="size-5 text-nila" aria-hidden="true" />}
        {isNew ? 'Baru masuk zona' : 'Zona lama'}
        <span className="tabular ml-auto grid size-6 place-items-center rounded-kecil border border-current text-xs">{areas.length}</span>
      </h2>
      {areas.length === 0 ? <p className="p-4 text-sm text-batu">Belum ada dusun baru di zona.</p> : (
        <ul className="divide-y divide-garis">
          {areas.map((area) => {
            const safe = area.safe + area.self_evacuated
            const value = percentage(safe, area.households)
            const key = dusunKey(area)
            return (
              <li key={key}>
                <button
                  type="button"
                  aria-pressed={key === selected}
                  onClick={() => onSelect(key)}
                  className="block w-full border-l-2 border-transparent px-3 py-3 text-left hover:bg-abu aria-pressed:border-nila aria-pressed:bg-nila-muda sm:px-4"
                >
                  <span className="flex items-center justify-between gap-2">
                    <span className="text-sm font-extrabold">{area.name}</span>
                    <span className="tabular flex shrink-0 items-center gap-1 text-sm font-extrabold">{value === 100 && <Check className="size-4 text-nila" aria-hidden="true" />}{value}%</span>
                  </span>
                  <span className="mt-1.5 block h-1.5 overflow-hidden rounded-kecil bg-abu-2" aria-hidden="true">
                    <span className="block h-full rounded-kecil bg-nila" style={{ width: `${value}%` }} />
                  </span>
                  <span className="mt-1.5 flex flex-wrap justify-between gap-x-2 text-[10px] font-semibold text-batu sm:text-[11px]">
                    <span>{number(safe)} / {number(area.households)} KK aman</span>
                    {area.done_at && <span>Selesai {formatJam(area.done_at)}</span>}
                    {!area.done_at && area.vulnerable_waiting > 0 && <span>{number(area.vulnerable_waiting)} rentan menunggu</span>}
                  </span>
                </button>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}

function ReportDownload({ episodeId }: { episodeId: string }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(false)

  async function download() {
    setBusy(true)
    setError(false)
    try {
      const report = await api.get<string>(`/api/ops/evac-progress/${encodeURIComponent(episodeId)}/report.md`)
      const url = URL.createObjectURL(new Blob([report], { type: 'text/markdown;charset=utf-8' }))
      const link = document.createElement('a')
      link.href = url
      link.download = 'laporan-pelaksanaan-evakuasi.md'
      link.click()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch {
      setError(true)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <button type="button" onClick={download} disabled={busy} className="inline-flex min-h-11 items-center gap-2 rounded-kontrol bg-nila px-4 text-sm font-extrabold text-white hover:bg-nila-tua disabled:opacity-70">
        <ArrowDownToLine className="size-4" aria-hidden="true" />{busy ? 'Menyiapkan laporan…' : 'Unduh laporan pelaksanaan'}
      </button>
      {error && <p role="alert" className="mt-2 text-xs font-semibold text-[#871d20]">Laporan belum bisa diunduh. Coba lagi.</p>}
    </div>
  )
}
