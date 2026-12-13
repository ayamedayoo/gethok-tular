import {
  Activity,
  BellRing,
  CircleHelp,
  GraduationCap,
  LocateFixed,
  LogIn,
  Mountain,
  Route as RouteIcon,
  type LucideIcon,
} from 'lucide-react'
import {
  Link,
  NavLink,
  Outlet,
  ScrollRestoration,
  useLocation,
} from 'react-router'
import { Brand } from '../components/Brand'
import { MockBanner } from '../components/MockBanner'
import { TurWarga } from '../components/Panduan'
import { mulaiTur } from '../lib/tur'
import { useJudulHalaman } from '../lib/judul'

type NavItem = {
  to: string
  label: string
  short: string
  icon: LucideIcon
  end?: boolean
}

const NAV: NavItem[] = [
  { to: '/', label: 'Gunung api', short: 'Gunung', icon: Mountain, end: true },
  { to: '/kabar', label: 'Kabar bencana', short: 'Kabar', icon: Activity },
  {
    to: '/lokasi',
    label: 'Cek lokasi saya',
    short: 'Lokasi',
    icon: LocateFixed,
  },
  { to: '/rute', label: 'Rute evakuasi', short: 'Rute', icon: RouteIcon },
  {
    to: '/langganan',
    label: 'Langganan kabar',
    short: 'Langganan',
    icon: BellRing,
  },
]

/** Materi belajar: di header layar lebar, di HP lewat beranda dan footer (bilah bawah sudah lima menu). */
const LEARN: NavItem = { to: '/belajar', label: 'Belajar siaga', short: 'Belajar', icon: GraduationCap }

export default function PublicLayout() {
  const { pathname } = useLocation()
  useJudulHalaman()
  // Detail gunung (/gunung/:kode) tetap bagian dari menu "Gunung api".
  const activeFor = (item: NavItem, isActive: boolean) =>
    isActive || (item.to === '/' && pathname.startsWith('/gunung/'))

  return (
    <div className="flex min-h-dvh flex-col">
      <ScrollRestoration />
      <TurWarga otomatis={pathname === '/'} />
      <MockBanner />
      <a
        className="sr-only focus:not-sr-only focus:bg-kertas focus:p-3"
        href="#isi"
      >
        Lewati navigasi
      </a>
      <header className="public-header sticky top-0 z-30 border-b">
        <div className="flex h-14 items-center gap-3 px-4 lg:gap-6 lg:px-6">
          <Brand inverse />
          <nav
            aria-label="Navigasi utama"
            className="public-nav hidden lg:block"
          >
            <ul className="flex items-center gap-1">
              {[...NAV, LEARN].map((item) => (
                <li key={item.to} className={item === LEARN ? 'hidden xl:block' : undefined}>
                  <NavLink
                    to={item.to}
                    data-tur={`nav-${item.short.toLowerCase()}`}
                    end={item.end}
                    className={({ isActive }) =>
                      `nav-option rounded-kontrol px-3 py-2 text-[14px] ${
                        activeFor(item, isActive)
                          ? 'bg-kertas/12 font-extrabold text-kertas'
                          : 'text-navy-300 hover:bg-kertas/10 hover:text-kertas'
                      }`
                    }
                  >
                    {item.label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
          <button
            type="button"
            onClick={() => mulaiTur('warga')}
            aria-label="Panduan memakai Gethok Tular"
            className="public-login nav-option ml-auto inline-flex min-w-11 justify-center gap-1.5 whitespace-nowrap rounded-kontrol px-2 py-2 text-[13px] sm:px-3"
          >
            <CircleHelp className="size-5 sm:size-4" aria-hidden="true" />
            <span className="hidden sm:inline">Panduan</span>
          </button>
          <Link
            to="/masuk"
            data-tur="masuk"
            className="public-login nav-option inline-flex gap-1.5 whitespace-nowrap rounded-kontrol px-2 py-2 text-[13px] sm:px-3"
          >
            <LogIn className="size-4" aria-hidden="true" />
            Masuk petugas
          </Link>
        </div>
      </header>

      <main id="isi" className="flex-1">
        <Outlet />
      </main>

      <footer className="public-footer border-t border-garis bg-abu-2 pb-20 lg:pb-0">
        <div className="space-y-2 px-4 py-6 text-[13px] leading-relaxed text-batu lg:px-6">
          <p>
            Gethok Tular · Sumber MAGMA Indonesia, PVMBG · Bukan kanal
            peringatan resmi PVMBG.
          </p>
          <p className="text-xs">
            Peta © OpenStreetMap contributors, OpenMapTiles.
          </p>
          <div className="flex flex-wrap gap-x-5" data-tur="bantuan">
            <Link className="nav-option inline-flex font-bold" to="/cek">
              Cek keaslian pesan
            </Link>
            <Link className="nav-option inline-flex font-bold" to="/keluarga">
              Cari keluarga
            </Link>
            <Link className="nav-option inline-flex font-bold" to="/dengar">
              Dengar kentongan
            </Link>
            <Link className="nav-option inline-flex font-bold" to="/wisata/MER">
              Wisatawan &amp; pendaki
            </Link>
            <Link className="nav-option inline-flex font-bold" to="/akses">
              Aksesibilitas
            </Link>
            <Link className="nav-option inline-flex font-bold" to="/belajar">
              Belajar siaga
            </Link>
            <Link className="nav-option inline-flex font-bold" to="/dampak">
              Ukuran keberhasilan
            </Link>
          </div>
        </div>
      </footer>

      <nav
        aria-label="Navigasi utama"
        className="bottom-nav fixed inset-x-0 bottom-0 z-30 border-t border-garis bg-kertas pb-[env(safe-area-inset-bottom)] lg:hidden"
      >
        <ul className="grid grid-cols-5">
          {NAV.map((item) => {
            const { to, short, icon: Icon, end } = item
            return (
              <li key={to}>
                <NavLink
                  to={to}
                  data-tur={`nav-${short.toLowerCase()}`}
                  end={end}
                  className={({ isActive }) =>
                    `nav-option flex flex-col items-center justify-center gap-0.5 py-2 text-[11.5px] ${activeFor(item, isActive) ? 'font-extrabold text-navy' : 'text-batu'}`
                  }
                >
                  {({ isActive }) => (
                    <>
                      <span
                        className={`rounded-full px-4 py-1 transition-colors duration-150 ${activeFor(item, isActive) ? 'bg-nila-muda' : ''}`}
                      >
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
