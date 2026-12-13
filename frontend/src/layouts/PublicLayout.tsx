import { BellRing, House, LocateFixed, LogIn, Route as RouteIcon, type LucideIcon } from 'lucide-react'
import { Link, NavLink, Outlet, useLocation } from 'react-router'
import { Brand } from '../components/Brand'
import { MockBanner } from '../components/MockBanner'

type NavItem = { to: string; label: string; short: string; icon: LucideIcon; end?: boolean }

const NAV: NavItem[] = [
  { to: '/', label: 'Beranda', short: 'Beranda', icon: House, end: true },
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
        <div className="mx-auto flex h-16 max-w-[1480px] items-center gap-5 px-4 sm:px-6 lg:gap-10 lg:px-8">
          <Brand />
          <nav aria-label="Navigasi utama" className="hidden md:block">
            <ul className="flex items-center gap-1">
              {NAV.map((item) => (
                <li key={item.to}>
                  <NavLink
                    to={item.to}
                    end={item.end}
                    className={({ isActive }) =>
                      `inline-flex h-16 items-center border-b-2 px-3 text-sm font-medium ${
                        activeFor(item, isActive) ? 'border-nila font-semibold text-nila-tua' : 'border-transparent text-batu hover:border-garis-kuat hover:text-basal'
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
            className="ml-auto inline-flex min-h-10 shrink-0 items-center gap-1.5 rounded-kontrol border border-garis-kuat px-2.5 text-xs font-semibold text-basal hover:border-nila hover:bg-nila-muda sm:px-3.5 sm:text-sm"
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
        <div className="mx-auto max-w-[1480px] space-y-2 px-4 py-6 text-[13px] leading-relaxed text-batu sm:px-6 lg:px-8">
          <p className="max-w-[70ch]">
            Data bencana di Gethok Tular bersumber dari MAGMA Indonesia, PVMBG dan ditampilkan apa adanya.{' '}
            <strong className="font-semibold text-basal">Gethok Tular bukan kanal peringatan resmi PVMBG.</strong> Saat keadaan
            darurat, ikuti arahan petugas desa dan BPBD.
          </p>
          <p>Dibuat untuk MAGMA API Hackathon 2026. Kredit citra dan peta dasar tersedia di panel atribusi peta.</p>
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
                    `flex flex-col items-center gap-0.5 border-t-2 py-1.5 text-[11px] ${activeFor(item, isActive) ? 'border-nila bg-nila-muda font-semibold text-nila-tua' : 'border-transparent text-batu'}`
                  }
                >
                  <Icon className="m-0.5 size-5" aria-hidden="true" />
                  {short}
                </NavLink>
              </li>
            )
          })}
        </ul>
      </nav>
    </div>
  )
}
