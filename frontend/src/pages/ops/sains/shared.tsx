import type { ReactNode } from 'react'
import { NavLink } from 'react-router'
import { TriangleAlert } from 'lucide-react'
import type { Role } from '../../../api/types'
import { SAINS_TABS, type ExtraSource } from './constants'
import type { SainsAttribution } from '../../../api/sains'
import { useAuth } from '../../../auth/context'
import { SourceBadge } from '../../../components/SourceBadge'
import { formatWaktu } from '../../../lib/time'


/** Sub-navigasi bagian "Sains & estimasi"; hanya menampilkan modul yang boleh dibuka peran ini. */
export function SainsTabs() {
  const { can } = useAuth()
  return (
    <nav aria-label="Modul sains dan estimasi" className="mb-5 overflow-x-auto">
      <ul className="flex gap-2">
        {SAINS_TABS.filter((t) => can(...t.roles)).map((t) => (
          <li key={t.to}>
            <NavLink
              to={t.to}
              className={({ isActive }) =>
                `inline-flex min-h-11 items-center whitespace-nowrap rounded-full px-4 text-sm font-bold ${
                  isActive ? 'bg-navy text-kertas' : 'bg-navy-100 text-navy hover:bg-navy-50'
                }`
              }
            >
              {t.label}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  )
}

/** Penanda ESTIMASI yang wajib tampil menonjol di setiap halaman estimasi. */
export function EstimasiBanner({ label, children }: { label?: string | null; children?: ReactNode }) {
  return (
    <div
      role="note"
      aria-label="Keterangan estimasi"
      className="mb-5 flex gap-3 rounded-2xl border-2 border-dashed border-yellow-500 bg-yellow-50 px-4 py-3 text-[14px] leading-snug text-yellow-950"
    >
      <TriangleAlert className="mt-0.5 size-5 shrink-0" aria-hidden="true" />
      <div>
        <p className="font-extrabold tracking-wide">ESTIMASI</p>
        <p className="font-semibold">{label || 'ESTIMASI — bukan informasi resmi PVMBG'}</p>
        <p className="mt-1">
          Hasil model Gethok Tular untuk membantu perencanaan, tidak menyatakan atau memprediksi status/level
          gunung api. Status resmi hanya dari MAGMA Indonesia (PVMBG); ikuti arahan BPBD.
        </p>
        {children}
      </div>
    </div>
  )
}

type Extra = ExtraSource

/** Atribusi: sumber MAGMA/PVMBG (SourceBadge) + sumber tambahan seperti Open-Meteo, OSM, Copernicus. */
export function SainsSource({
  attribution,
  simulated,
  extra = [],
}: {
  attribution: SainsAttribution | null | undefined
  simulated?: boolean
  extra?: Extra[]
}) {
  const sources = [...(attribution?.additional_sources ?? []), ...extra]
  return (
    <div className="mt-5">
      <SourceBadge attribution={attribution} simulated={simulated} />
      {sources.length > 0 && (
        <div className="mt-2 text-[12.5px] leading-snug text-batu">
          <p className="font-semibold text-basal">Sumber tambahan:</p>
          <ul className="mt-0.5 list-disc pl-5">
            {sources.map((s) => (
              <li key={s.source}>
                {s.url ? (
                  <a href={s.url} target="_blank" rel="noreferrer" className="underline">
                    {s.source}
                  </a>
                ) : (
                  s.source
                )}
                {s.license && ` (${s.license})`}
                {s.used_for && ` — ${s.used_for}`}
                {s.fetched_at && `, diambil ${formatWaktu(s.fetched_at)}`}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}


export function RoleGate({ roles, children }: { roles: Role[]; children: ReactNode }) {
  const { can } = useAuth()
  if (can(...roles)) return children
  return (
    <div role="alert" className="panel">
      <h2 className="text-lg font-bold">Akses terbatas</h2>
      <p className="mt-2 text-sm">Peran Anda tidak memiliki akses ke modul ini.</p>
    </div>
  )
}

