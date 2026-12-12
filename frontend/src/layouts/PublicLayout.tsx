import { BellRing, LocateFixed, LogIn, Mountain, Route as RouteIcon, type LucideIcon } from 'lucide-react'
import { Link, NavLink, Outlet, useLocation } from 'react-router'
import { Brand } from '../components/Brand'
import { MockBanner } from '../components/MockBanner'

type NavItem = { to: string; label: string; short: string; icon: LucideIcon; end?: boolean }

const NAV: NavItem[] = [
  { to: '/', label: 'Gunung api', short: 'Gunung', icon: Mountain, end: true },
  { to: '/lokasi', label: 'Cek lokasi saya', short: 'Lokasi', icon: LocateFixed },
  { to: '/rute', label: 'Rute evakuasi', short: 'Rute', icon: RouteIcon },
  { to: '/langganan', label: 'Langganan kabar', short: 'Langganan', icon: BellRing },
]

export default function PublicLayout() {
  const { pathname } = useLocation()
  // Detail gunung (/gunung/:kode) tetap bagian dari menu "Gunung api".
  const activeFor = (item: NavItem, isActive: boolean) => isActive || (item.to === '/' && pathname.startsWith('/gunung/'))

  return (
    <div className="flex min-h-dvh flex-col">
      <MockBanner />
      <header className="sticky top-0 z-30 border-b border-garis bg-kertas">
        <div className="flex h-14 items-center gap-6 px-4 lg:px-6">
          <Brand />
          <nav aria-label="Navigasi utama" className="hidden md:block">
            <ul className="flex items-center gap-1">
              {NAV.map((item) => (
                <li key={item.to}>
                  <NavLink
                    to={item.to}
                    end={item.end}
                    className={({ isActive }) =>
                      `rounded-kontrol px-3 py-2 text-[15px] transition-colors duration-150 ${
                        activeFor(item, isActive) ? 'bg-nila-muda font-semibold text-nila-tua' : 'text-batu hover:bg-abu hover:text-basal'
                      }`
                    }
                  >
                    {item.label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
          <Link
            to="/masuk"
            className="ml-auto inline-flex items-center gap-1.5 rounded-kontrol px-3 py-2 text-[15px] text-batu hover:bg-abu hover:text-basal"
          >
            <LogIn className="size-4" aria-hidden="true" />
            Masuk petugas
          </Link>
        </div>
      </header>

      <main id="isi" className="flex-1 pb-20 md:pb-0">
        <Outlet />
      </main>

      <footer className="border-t border-garis bg-abu-2 pb-20 md:pb-0">
        <div className="space-y-2 px-4 py-6 text-[13px] leading-relaxed text-batu lg:px-6">
          <p className="max-w-[70ch]">
            Data bencana di Gethok Tular bersumber dari MAGMA Indonesia, PVMBG dan ditampilkan apa adanya.{' '}
            <strong className="font-semibold text-basal">Gethok Tular bukan kanal peringatan resmi PVMBG.</strong> Saat keadaan
            darurat, ikuti arahan petugas desa dan BPBD.
          </p>
          <p>Peta dasar © OpenStreetMap contributors, © OpenMapTiles. Dibuat untuk MAGMA API Hackathon 2026.</p>
        </div>
      </footer>

      <nav
        aria-label="Navigasi utama"
        className="fixed inset-x-0 bottom-0 z-30 border-t border-garis bg-kertas pb-[env(safe-area-inset-bottom)] md:hidden"
      >
        <ul className="grid grid-cols-4">
          {NAV.map((item) => {
            const { to, short, icon: Icon, end } = item
            return (
              <li key={to}>
                <NavLink
                  to={to}
                  end={end}
                  className={({ isActive }) =>
                    `flex flex-col items-center gap-0.5 py-2 text-[12px] ${activeFor(item, isActive) ? 'font-semibold text-nila-tua' : 'text-batu'}`
                  }
                >
                  {({ isActive }) => (
                    <>
                      <span className={`rounded-full px-4 py-1 transition-colors duration-150 ${activeFor(item, isActive) ? 'bg-nila-muda' : ''}`}>
                        <Icon className="size-5" aria-hidden="true" />
                      </span>
                      {short}
                    </>
                  )}
                </NavLink>
              </li>
            )
          })}
        </ul>
      </nav>
    </div>
  )
}
