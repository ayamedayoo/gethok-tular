import { CircleHelp, LogOut } from 'lucide-react'
import {
  NavLink,
  Outlet,
  ScrollRestoration,
  useNavigate,
  useLocation,
} from 'react-router'
import { useEffect, useRef } from 'react'
import { ROLE_LABEL, useAuth } from '../auth/context'
import { Brand } from '../components/Brand'
import { MockBanner } from '../components/MockBanner'
import { TurPetugas } from '../components/PanduanPetugas'
import { mulaiTur } from '../lib/tur'
import { useJudulHalaman } from '../lib/judul'
import { NAV } from './opsNav'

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
  useJudulHalaman()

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
      <TurPetugas otomatis items={items.map((n) => n.to)} />
      <div className="flex flex-1 flex-col lg:flex-row">
        <aside className="border-b border-navy-700 bg-navy text-kertas lg:sticky lg:top-0 lg:h-dvh lg:w-56 lg:shrink-0 lg:border-r lg:border-b-0">
          <div className="flex items-center justify-between px-4 py-3 lg:py-4">
            <Brand to="/ops" inverse />
            <div className="flex items-center gap-1 lg:hidden">
              <button
                type="button"
                className="nav-option inline-flex min-w-11 items-center justify-center gap-1 text-sm"
                onClick={() => mulaiTur('petugas')}
              >
                <CircleHelp className="size-4" aria-hidden="true" />
                Panduan
              </button>
              <button
                type="button"
                className="nav-option inline-flex min-w-11 justify-center text-sm"
                onClick={keluar}
              >
                Keluar
              </button>
            </div>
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
                    data-tur={`ops-${to.split('/').pop()}`}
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
                onClick={() => mulaiTur('petugas')}
                className="nav-option mt-3 flex gap-1.5 text-[13px] text-navy-300 hover:text-kertas"
              >
                <CircleHelp className="size-4" aria-hidden="true" />
                Panduan petugas
              </button>
              <button
                type="button"
                onClick={keluar}
                className="nav-option inline-flex mt-1 gap-1.5 text-[13px] text-navy-300 hover:text-kertas"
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
