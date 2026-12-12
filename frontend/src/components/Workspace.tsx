import type { ReactNode } from 'react'
import { House, LoaderCircle, TriangleAlert } from 'lucide-react'
import { Link } from 'react-router'
import { SourceBadge } from './SourceBadge'
import type { Attribution } from '../api/types'

export function Screen({
  title,
  subtitle,
  children,
  action,
}: {
  title: string
  subtitle?: string
  children: ReactNode
  action?: ReactNode
}) {
  return (
    <div className="workspace">
      <header className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight sm:text-3xl">
            {title}
          </h1>
          {subtitle && <p className="mt-1 text-sm text-batu">{subtitle}</p>}
        </div>
        {action}
      </header>
      {children}
    </div>
  )
}
export function Panel({
  title,
  children,
  className = '',
}: {
  title?: string
  children: ReactNode
  className?: string
}) {
  return (
    <section className={`panel ${className}`}>
      {title && <h2 className="mb-4 text-lg font-bold">{title}</h2>}
      {children}
    </section>
  )
}
export function Notice({ children }: { children: ReactNode }) {
  return (
    <p role="status" className="notice">
      <TriangleAlert className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <span>{children}</span>
    </p>
  )
}
export function DataState({
  pending,
  error,
  empty = false,
  children,
}: {
  pending: boolean
  error: Error | null
  empty?: boolean
  children: ReactNode
}) {
  if (pending)
    return (
      <p role="status" className="flex items-center gap-2 py-8 text-batu">
        <LoaderCircle className="size-4 animate-spin" />
        Memuat data…
      </p>
    )
  if (error)
    return (
      <Notice>
        {error.message}{' '}
        <button className="underline" onClick={() => window.location.reload()}>
          Coba lagi
        </button>
      </Notice>
    )
  if (empty)
    return (
      <Panel>
        <p>Belum ada episode evakuasi aktif.</p>
        <Link className="btn mt-4" to="/ops/simulasi">
          Buka mode simulasi
        </Link>
      </Panel>
    )
  return children
}
export function DataSource({
  attribution,
  simulated,
}: {
  attribution?: Attribution | null
  simulated?: boolean
}) {
  return (
    <SourceBadge
      className="mt-5"
      attribution={attribution}
      simulated={simulated}
    />
  )
}
export function Percent({ safe, total }: { safe: number; total: number }) {
  const n = total ? Math.min(100, Math.round((100 * safe) / total)) : 0
  return (
    <div>
      <div className="mb-2 flex justify-between text-sm">
        <span>
          {safe} / {total} KK aman
        </span>
        <strong>{n}%</strong>
      </div>
      <div
        role="progressbar"
        aria-valuenow={n}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Keluarga aman"
        className="h-2 overflow-hidden rounded-full bg-nila-muda"
      >
        <div
          className="h-full rounded-full bg-nila"
          style={{ width: `${n}%` }}
        />
      </div>
    </div>
  )
}
export function Metric({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div className="rounded-panel border border-garis bg-kertas p-4">
      <p className="text-xs text-batu">{label}</p>
      <p className="tabular mt-1 text-3xl font-extrabold">{value}</p>
    </div>
  )
}
export function Occupancy({
  occupied,
  capacity,
}: {
  occupied: number
  capacity: number
}) {
  const percent = capacity ? (100 * occupied) / capacity : 0
  return (
    <span
      className={`occupancy ${percent > 90 ? 'occupied-full' : percent >= 70 ? 'occupied-busy' : 'occupied-free'}`}
    >
      <House className="size-4" aria-hidden="true" />
      {occupied}/{capacity} · {Math.round(percent)}%
    </span>
  )
}
