import { useBackendEvents } from './api/events'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Suspense, type ReactNode } from 'react'
import { createBrowserRouter } from 'react-router'
import { RouterProvider } from 'react-router/dom'
import { useHealth } from './api/queries'
import { AuthProvider } from './auth/AuthProvider'
import { RequireAuth } from './auth/RequireAuth'
import { SimulationWatermark } from './components/SimulationWatermark'
import OpsLayout from './layouts/OpsLayout'
import PublicLayout from './layouts/PublicLayout'
import MasukPage from './pages/MasukPage'
import NotFoundPage from './pages/NotFoundPage'
import RouteErrorPage from './pages/RouteErrorPage'
import { lazyMuat } from './lib/muatUlang'

// Halaman berpeta dimuat terpisah supaya muatan awal di HP tetap kecil.
const GunungPage = lazyMuat(() => import('./pages/public/GunungPage'))
const LokasiPage = lazyMuat(() => import('./pages/public/LokasiPage'))
const RutePage = lazyMuat(() => import('./pages/public/RutePage'))
const LanggananPage = lazyMuat(() => import('./pages/public/LanggananPage'))
const KabarListPage = lazyMuat(() => import('./pages/public/KabarListPage'))
const KabarPage = lazyMuat(() => import('./pages/public/KabarPage'))
const BelajarPage = lazyMuat(() => import('./pages/public/BelajarPage'))
const DampakPage = lazyMuat(() => import('./pages/public/DampakPage'))
const DashboardPage = lazyMuat(() => import('./pages/ops/DashboardPage'))
const AbsenPage = lazyMuat(() => import('./pages/ops/AbsenPage'))
const ZonaPage = lazyMuat(() => import('./pages/ops/ZonaPage'))
const JalanPage = lazyMuat(() => import('./pages/ops/JalanPage'))
const GladiPage = lazyMuat(() => import('./pages/ops/GladiPage'))
const KerusakanPage = lazyMuat(() => import('./pages/ops/KerusakanPage'))
const PoskoPage = lazyMuat(() => import('./pages/ops/PoskoPage'))
const SimulasiPage = lazyMuat(() => import('./pages/ops/SimulasiPage'))

const warga = () => import('./pages/public/WargaPages')
const DengarPage = lazyMuat(() => warga().then((m) => ({ default: m.DengarPage })))
const PapanPage = lazyMuat(() => warga().then((m) => ({ default: m.PapanPage })))
const WisataPage = lazyMuat(() => warga().then((m) => ({ default: m.WisataPage })))
const AksesPage = lazyMuat(() => warga().then((m) => ({ default: m.AksesPage })))

const VerifyPage = lazyMuat(() =>
  import('./pages/public/ExtraPages').then((m) => ({ default: m.VerifyPage })),
)
const FamilyPage = lazyMuat(() =>
  import('./pages/public/ExtraPages').then((m) => ({ default: m.FamilyPage })),
)
const KentonganPage = lazyMuat(() =>
  import('./pages/ops/ExtraPages').then((m) => ({ default: m.KentonganPage })),
)
const PickupPage = lazyMuat(() =>
  import('./pages/ops/ExtraPages').then((m) => ({ default: m.PickupPage })),
)
const LogisticsPage = lazyMuat(() =>
  import('./pages/ops/ExtraPages').then((m) => ({ default: m.LogisticsPage })),
)
const SainsIndexPage = lazyMuat(() =>
  import('./pages/ops/SainsPages').then((m) => ({ default: m.SainsIndexPage })),
)
const AbuPage = lazyMuat(() =>
  import('./pages/ops/SainsPages').then((m) => ({ default: m.AbuPage })),
)
const LaharPage = lazyMuat(() =>
  import('./pages/ops/SainsPages').then((m) => ({ default: m.LaharPage })),
)
const GuncanganPage = lazyMuat(() =>
  import('./pages/ops/SainsPages').then((m) => ({ default: m.GuncanganPage })),
)
const RantaiPage = lazyMuat(() =>
  import('./pages/ops/SainsPages').then((m) => ({ default: m.RantaiPage })),
)
const HelicorderPage = lazyMuat(() =>
  import('./pages/ops/SainsPages').then((m) => ({ default: m.HelicorderPage })),
)
const SarPage = lazyMuat(() =>
  import('./pages/ops/SainsPages').then((m) => ({ default: m.SarPage })),
)
const KanalPage = lazyMuat(() => import('./pages/ops/KanalPage'))

function Page({ children }: { children: ReactNode }) {
  return (
    <Suspense
      fallback={
        <div className="px-4 py-10 text-sm text-batu" role="status">
          Memuat halaman…
        </div>
      }
    >
      {children}
    </Suspense>
  )
}

// Status simulasi dibaca dari /api/public/health di tingkat aplikasi, supaya watermark
// ikut tampil di halaman tanpa layout seperti /masuk.
function SimulationGuard() {
  useBackendEvents()
  useHealth()
  return <SimulationWatermark />
}

const router = createBrowserRouter([{ errorElement: <RouteErrorPage />, children: [
  {
    element: <PublicLayout />,
    children: [
      {
        index: true,
        element: (
          <Page>
            <GunungPage />
          </Page>
        ),
      },
      {
        path: 'gunung/:code',
        element: (
          <Page>
            <GunungPage />
          </Page>
        ),
      },
      {
        path: 'dengar',
        element: (
          <Page>
            <DengarPage />
          </Page>
        ),
      },
      {
        path: 'wisata/:code',
        element: (
          <Page>
            <WisataPage />
          </Page>
        ),
      },
      {
        path: 'akses',
        element: (
          <Page>
            <AksesPage />
          </Page>
        ),
      },
      {
        path: 'cek',
        element: (
          <Page>
            <VerifyPage />
          </Page>
        ),
      },
      {
        path: 'belajar',
        element: (
          <Page>
            <BelajarPage />
          </Page>
        ),
      },
      {
        path: 'dampak',
        element: (
          <Page>
            <DampakPage />
          </Page>
        ),
      },
      {
        path: 'keluarga',
        element: (
          <Page>
            <FamilyPage />
          </Page>
        ),
      },
      {
        path: 'lokasi',
        element: (
          <Page>
            <LokasiPage />
          </Page>
        ),
      },
      {
        path: 'rute',
        element: (
          <Page>
            <RutePage />
          </Page>
        ),
      },
      {
        path: 'langganan',
        element: (
          <Page>
            <LanggananPage />
          </Page>
        ),
      },
      {
        path: 'langganan/:regionId',
        element: (
          <Page>
            <LanggananPage />
          </Page>
        ),
      },
      {
        path: 'kabar',
        element: (
          <Page>
            <KabarListPage />
          </Page>
        ),
      },
      {
        path: 'kabar/:id',
        element: (
          <Page>
            <KabarPage />
          </Page>
        ),
      },
    ],
  },
  { path: 'masuk', element: <MasukPage /> },
  {
    path: 'papan/:regionId',
    element: (
      <Page>
        <PapanPage />
      </Page>
    ),
  },
  {
    path: 'ops',
    element: (
      <RequireAuth>
        <OpsLayout />
      </RequireAuth>
    ),
    children: [
      {
        index: true,
        element: (
          <Page>
            <DashboardPage />
          </Page>
        ),
      },
      {
        path: 'absen',
        element: (
          <Page>
            <AbsenPage />
          </Page>
        ),
      },
      {
        path: 'zona',
        element: (
          <Page>
            <ZonaPage />
          </Page>
        ),
      },
      {
        path: 'jalan',
        element: (
          <Page>
            <JalanPage />
          </Page>
        ),
      },
      {
        path: 'posko',
        element: (
          <Page>
            <PoskoPage />
          </Page>
        ),
      },
      {
        path: 'kentongan',
        element: (
          <Page>
            <KentonganPage />
          </Page>
        ),
      },
      {
        path: 'jemput',
        element: (
          <Page>
            <PickupPage />
          </Page>
        ),
      },
      {
        path: 'logistik',
        element: (
          <Page>
            <LogisticsPage />
          </Page>
        ),
      },
      {
        path: 'sains',
        element: (
          <Page>
            <SainsIndexPage />
          </Page>
        ),
      },
      {
        path: 'gladi',
        element: (
          <Page>
            <GladiPage />
          </Page>
        ),
      },
      {
        path: 'sains/abu',
        element: (
          <Page>
            <AbuPage />
          </Page>
        ),
      },
      {
        path: 'sains/lahar',
        element: (
          <Page>
            <LaharPage />
          </Page>
        ),
      },
      {
        path: 'sains/guncangan',
        element: (
          <Page>
            <GuncanganPage />
          </Page>
        ),
      },
      {
        path: 'sains/rantai',
        element: (
          <Page>
            <RantaiPage />
          </Page>
        ),
      },
      {
        path: 'sains/helicorder',
        element: (
          <Page>
            <HelicorderPage />
          </Page>
        ),
      },
      {
        path: 'sains/sar',
        element: (
          <Page>
            <SarPage />
          </Page>
        ),
      },
      {
        path: 'kanal',
        element: (
          <Page>
            <KanalPage />
          </Page>
        ),
      },
      {
        path: 'kerusakan',
        element: (
          <Page>
            <KerusakanPage />
          </Page>
        ),
      },
      {
        path: 'simulasi',
        element: (
          <Page>
            <SimulasiPage />
          </Page>
        ),
      },
    ],
  },
  { path: '*', element: <NotFoundPage /> },
] }], { basename: import.meta.env.BASE_URL.replace(/\/$/, '') || '/' })

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 20_000, retry: 1, refetchOnWindowFocus: true },
  },
})

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <SimulationGuard />
        <RouterProvider router={router} />
      </AuthProvider>
    </QueryClientProvider>
  )
}
