import {
  Boxes,
  Footprints,
  HousePlus,
  Radio,
  RouteOff,
  Truck,
  ClipboardCheck,
  FlaskConical,
  LayoutDashboard,
  LogOut,
  MessageSquareText,
  Microscope,
  Shapes,
  Tent,
  type LucideIcon,
} from 'lucide-react'
import {
  NavLink,
  Outlet,
  ScrollRestoration,
  useNavigate,
  useLocation,
} from 'react-router'
import { useEffect, useRef } from 'react'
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
  {
    to: '/ops/jalan',
    label: 'Jalan putus',
    icon: RouteOff,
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
    to: '/ops/sains',
    label: 'Sains & estimasi',
    icon: Microscope,
    roles: ['bpbd', 'desa', 'pengamat'],
  },
  {
    to: '/ops/kanal',
    label: 'Kanal SMS/WA',
    icon: MessageSquareText,
    roles: ['bpbd', 'desa'],
  },
  {
    to: '/ops/kerusakan',
    label: 'Kerusakan',
    icon: HousePlus,
    roles: ['bpbd', 'desa', 'posko'],
  },
  { to: '/ops/gladi', label: 'Gladi digital', icon: Footprints, roles: ['bpbd'] },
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
  const navRef = useRef<HTMLElement>(null)
  useEffect(() => {
    navRef.current
      ?.querySelector<HTMLElement>('[aria-current="page"]')
      ?.scrollIntoView({ block: 'nearest', inline: 'center' })
  }, [location.pathname])
  const items = NAV.filter((n) => can(...n.roles))

  async function keluar() {
    await logout()
    navigate('/masuk', { replace: true })
  }

  // Sub-halaman (mis. /ops/sains/abu) mengikuti hak akses entri navigasi induknya.
  const target =
    NAV.find((n) => n.to === location.pathname) ??
    NAV.find((n) => n.to !== '/ops' && location.pathname.startsWith(n.to + '/'))
  const allowed = target && can(...target.roles)

  return (
    <div className="ops-layout flex min-h-dvh flex-col">
      <ScrollRestoration />
      <MockBanner />
      <div className="flex flex-1 flex-col lg:flex-row">
        <aside className="border-b border-navy-700 bg-navy text-kertas lg:sticky lg:top-0 lg:h-dvh lg:w-56 lg:shrink-0 lg:border-r lg:border-b-0">
          <div className="flex items-center justify-between px-4 py-3 lg:py-4">
            <Brand to="/ops" inverse />
            <button
              className="nav-option inline-flex min-w-11 justify-center text-sm lg:hidden"
              onClick={keluar}
            >
              Keluar
            </button>
          </div>
          <nav
            ref={navRef}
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
                      `nav-option flex items-center gap-2.5 whitespace-nowrap rounded-kontrol px-3 py-3 text-[14px] ${
                        isActive
                          ? 'bg-navy-100 font-extrabold text-navy'
                          : 'text-navy-300 hover:bg-kertas/10 hover:text-kertas'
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
            <div className="hidden border-t border-navy-700 px-4 py-5 lg:block">
              <p className="text-sm font-semibold">{user.display_name}</p>
              <p className="text-[12px] text-navy-300">
                {ROLE_LABEL[user.role]}
              </p>
              <button
                type="button"
                onClick={keluar}
                className="nav-option inline-flex mt-3 gap-1.5 text-[13px] text-navy-300 hover:text-kertas"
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
          <footer className="ops-legal">
            Sumber kabar bencana: MAGMA Indonesia, PVMBG. Data warga dan pengungsian dikelola BPBD dan
            desa; pada versi lomba ini seluruhnya sintetis. Gethok Tular bukan kanal peringatan resmi PVMBG.
          </footer>
        </main>
      </div>
    </div>
  )
}
