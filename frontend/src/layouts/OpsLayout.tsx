import {
  Boxes,
  Radio,
  Truck,
  ClipboardCheck,
  FlaskConical,
  LayoutDashboard,
  LogOut,
  Shapes,
  Tent,
  type LucideIcon,
} from 'lucide-react'
import { NavLink, Outlet, useNavigate, useLocation } from 'react-router'
import type { Role } from '../api/types'
import { ROLE_LABEL, useAuth } from '../auth/context'
import { Brand } from '../components/Brand'
import { MockBanner } from '../components/MockBanner'

type NavItem = {
  to: string
  label: string
  icon: LucideIcon
  roles: Role[]
  end?: boolean
}

const NAV: NavItem[] = [
  {
    to: '/ops',
    label: 'Ringkasan',
    icon: LayoutDashboard,
    roles: ['bpbd', 'desa'],
    end: true,
  },
  {
    to: '/ops/absen',
    label: 'Absen evakuasi',
    icon: ClipboardCheck,
    roles: ['bpbd', 'desa'],
  },
  {
    to: '/ops/zona',
    label: 'Zona bahaya',
    icon: Shapes,
    roles: ['bpbd', 'desa'],
  },
  { to: '/ops/posko', label: 'Posko', icon: Tent, roles: ['bpbd', 'posko'] },
  {
    to: '/ops/kentongan',
    label: 'Kentongan',
    icon: Radio,
    roles: ['bpbd', 'desa'],
  },
  {
    to: '/ops/jemput',
    label: 'Jemput prioritas',
    icon: Truck,
    roles: ['bpbd', 'desa'],
  },
  { to: '/ops/logistik', label: 'Logistik', icon: Boxes, roles: ['bpbd'] },
  {
    to: '/ops/simulasi',
    label: 'Mode simulasi',
    icon: FlaskConical,
    roles: [],
  },
]

export default function OpsLayout() {
  const { user, can, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const items = NAV.filter((n) => can(...n.roles))

  async function keluar() {
    await logout()
    navigate('/masuk', { replace: true })
  }

  const target = NAV.find((n) => n.to === location.pathname)
  const allowed = target && can(...target.roles)

  return (
    <div className="ops-layout flex min-h-dvh flex-col">
      <MockBanner />
      <div className="flex flex-1 flex-col lg:flex-row">
        <aside className="border-b border-garis bg-abu-2 lg:w-56 lg:shrink-0 lg:border-r lg:border-b-0">
          <div className="flex items-center justify-between px-4 py-3 lg:py-4">
            <Brand to="/ops" />
            <button className="text-sm lg:hidden" onClick={keluar}>
              Keluar
            </button>
          </div>
          <nav
            aria-label="Navigasi petugas"
            className="overflow-x-auto px-2 pb-2 lg:px-3"
          >
            <ul className="flex gap-1 lg:flex-col">
              {items.map(({ to, label, icon: Icon, end }) => (
                <li key={to}>
                  <NavLink
                    to={to}
                    end={end}
                    className={({ isActive }) =>
                      `flex items-center gap-2.5 whitespace-nowrap rounded-kontrol px-3 py-2 text-[15px] transition-colors duration-150 ${
                        isActive
                          ? 'bg-kertas font-semibold text-nila-tua shadow-[0_1px_2px_rgb(31_35_40/0.08)]'
                          : 'text-batu hover:bg-kertas/60 hover:text-basal'
                      }`
                    }
                  >
                    <Icon className="size-[18px] shrink-0" aria-hidden="true" />
                    {label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
          {user && (
            <div className="hidden border-t border-garis px-4 py-4 lg:block">
              <p className="text-sm font-semibold">{user.display_name}</p>
              <p className="text-[13px] text-batu">{ROLE_LABEL[user.role]}</p>
              <button
                type="button"
                onClick={keluar}
                className="mt-3 inline-flex items-center gap-1.5 text-[13px] text-batu hover:text-basal"
              >
                <LogOut className="size-4" aria-hidden="true" />
                Keluar
              </button>
            </div>
          )}
        </aside>
        <main id="isi" className="min-w-0 flex-1">
          {allowed ? (
            <Outlet />
          ) : (
            <div className="workspace" role="alert">
              <h1 className="text-xl font-bold">Akses terbatas</h1>
              <p className="mt-2">
                Peran Anda tidak memiliki akses ke halaman ini.
              </p>
            </div>
          )}
        </main>
      </div>
    </div>
  )
}
