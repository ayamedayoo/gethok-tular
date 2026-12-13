import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { lazy, Suspense, type ReactNode } from 'react'
import { createBrowserRouter, Outlet, ScrollRestoration, type RouteObject } from 'react-router'
import { RouterProvider } from 'react-router/dom'
import { useHealth } from './api/queries'
import { AuthProvider } from './auth/AuthProvider'
import { RequireAuth } from './auth/RequireAuth'
import { SimulationWatermark } from './components/SimulationWatermark'
import OpsLayout from './layouts/OpsLayout'
import PublicLayout from './layouts/PublicLayout'
import MasukPage from './pages/MasukPage'
import NotFoundPage from './pages/NotFoundPage'

// Halaman berpeta dimuat terpisah supaya muatan awal di HP tetap kecil.
const GunungPage = lazy(() => import('./pages/public/GunungPage'))
const LokasiPage = lazy(() => import('./pages/public/LokasiPage'))
const RutePage = lazy(() => import('./pages/public/RutePage'))
const LanggananPage = lazy(() => import('./pages/public/LanggananPage'))
const KabarPage = lazy(() => import('./pages/public/KabarPage'))
const DashboardPage = lazy(() => import('./pages/ops/DashboardPage'))
const AbsenPage = lazy(() => import('./pages/ops/AbsenPage'))
const ZonaPage = lazy(() => import('./pages/ops/ZonaPage'))
const PoskoPage = lazy(() => import('./pages/ops/PoskoPage'))
const SimulasiPage = lazy(() => import('./pages/ops/SimulasiPage'))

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
  useHealth()
  return <SimulationWatermark />
}

const routes: RouteObject[] = [
  {
    element: <PublicLayout />,
    children: [
      { index: true, element: <Page><GunungPage /></Page> },
      { path: 'gunung/:code', element: <Page><GunungPage /></Page> },
      { path: 'lokasi', element: <Page><LokasiPage /></Page> },
      { path: 'rute', element: <Page><RutePage /></Page> },
      { path: 'langganan', element: <Page><LanggananPage /></Page> },
      { path: 'langganan/:regionId', element: <Page><LanggananPage /></Page> },
      { path: 'kabar/:id', element: <Page><KabarPage /></Page> },
    ],
  },
  { path: 'masuk', element: <MasukPage /> },
  {
    path: 'ops',
    element: (
      <RequireAuth>
        <OpsLayout />
      </RequireAuth>
    ),
    children: [
      { index: true, element: <Page><DashboardPage /></Page> },
      { path: 'absen', element: <Page><AbsenPage /></Page> },
      { path: 'zona', element: <Page><ZonaPage /></Page> },
      { path: 'posko', element: <Page><PoskoPage /></Page> },
      { path: 'simulasi', element: <Page><SimulasiPage /></Page> },
    ],
  },
  { path: '*', element: <NotFoundPage /> },
]

const router = createBrowserRouter([{
  element: <><Outlet /><ScrollRestoration /></>,
  children: routes,
}])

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
