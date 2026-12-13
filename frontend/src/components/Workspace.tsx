import type { ReactNode } from 'react'
import {
  Activity,
  Bell,
  Boxes,
  ClipboardCheck,
  CloudOff,
  FlaskConical,
  Gauge,
  GraduationCap,
  Footprints,
  HousePlus,
  House,
  LayoutDashboard,
  LoaderCircle,
  LocateFixed,
  MapPinned,
  Radio,
  Route,
  RouteOff,
  ShieldCheck,
  Tent,
  Truck,
  Users,
  Info,
  Microscope,
  MessageSquareText,
  type LucideIcon,
} from 'lucide-react'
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
  const icons: Record<string, LucideIcon> = {
    'Cek lokasi saya': LocateFixed,
    'Kabar kebencanaan': Activity,
    'Detail kabar': Activity,
    'Rute evakuasi': Route,
    'Langganan kabar': Bell,
    'Cek keaslian pesan': ShieldCheck,
    'Cari keluarga': Users,
    'Ringkasan wilayah': LayoutDashboard,
    'Zona bahaya': MapPinned,
    'Jalan putus': RouteOff,
    'Gladi digital': Footprints,
    'Laporan kerusakan': HousePlus,
    'Absen evakuasi': ClipboardCheck,
    'Posko pengungsian': Tent,
    'Kentongan desa': Radio,
    'Jemput prioritas': Truck,
    'Kebutuhan logistik': Boxes,
    'Mode simulasi': FlaskConical,
    'Estimasi hujan abu': Microscope,
    'Pantauan lahar': Microscope,
    'Estimasi guncangan gempa': Microscope,
    'Rantai bahaya': Microscope,
    'Pembaca helicorder': Microscope,
    'Perubahan permukaan (radar)': Microscope,
    'Kanal SMS/WA': MessageSquareText,
    'Belajar siaga': GraduationCap,
    'Ukuran keberhasilan': Gauge,
  }
  const Icon = icons[title] ?? MapPinned
  return (
    <div className="workspace">
      <header className="workspace-header">
        <div className="workspace-heading">
          <span className="workspace-symbol">
            <Icon aria-hidden="true" />
          </span>
          <div>
            <h1>{title}</h1>
            {subtitle && <p>{subtitle}</p>}
          </div>
        </div>
        {action}
      </header>
      <div className="workspace-body">{children}</div>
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
      <Info className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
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
      <div role="status" className="loading-state">
        <LoaderCircle className="size-4 animate-spin" />
        <span>Memuat data…</span>
        <div className="loading-lines" aria-hidden="true">
          <span />
          <span />
          <span />
        </div>
      </div>
    )
  if (error)
    return (
      <section className="empty-state" role="alert">
        <span className="empty-state-icon">
          <CloudOff aria-hidden="true" />
        </span>
        <h2>Gagal memuat data</h2>
        <p>{error.message}</p>
        <button
          className="btn-secondary"
          onClick={() => window.location.reload()}
        >
          Coba lagi
        </button>
      </section>
    )
  if (empty)
    return (
      <section className="empty-state">
        <span className="empty-state-icon">
          <ClipboardCheck aria-hidden="true" />
        </span>
        <h2>Belum ada episode evakuasi aktif.</h2>
        <Link className="btn mt-4" to="/ops/simulasi">
          Buka mode simulasi
        </Link>
      </section>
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
    <div className="metric-card">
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

export function ShelterLoad({
  name,
  occupied,
  capacity,
  inZone = false,
}: {
  name: string
  occupied: number
  capacity: number
  inZone?: boolean
}) {
  const percent = capacity > 0 ? (occupied / capacity) * 100 : 0
  return (
    <article className="shelter-load">
      <header>
        <strong>{name}</strong>
        <Occupancy occupied={occupied} capacity={capacity} />
      </header>
      <div
        className={`shelter-load-track ${percent > 90 ? 'load-full' : percent >= 70 ? 'load-busy' : 'load-free'}`}
        role="img"
        aria-label={`${name}, ${occupied} dari ${capacity} tempat terisi`}
      >
        <span style={{ width: `${Math.min(100, Math.max(0, percent))}%` }} />
      </div>
      <p>
        {occupied} / {capacity} tempat terisi
        {inZone && <b>Harus dikosongkan</b>}
      </p>
    </article>
  )
}
