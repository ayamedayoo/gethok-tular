import { useRouteError } from 'react-router'
import { Brand } from '../components/Brand'
import { galatVersiLama } from '../lib/muatUlang'

/** Pengganti layar galat bawaan React Router: bahasa warga, tanpa jejak teknis. */
export default function RouteErrorPage() {
  const galat = useRouteError()
  const versi = galatVersiLama(galat)
  return (
    <div className="mx-auto flex min-h-dvh max-w-md flex-col justify-center px-5">
      <Brand />
      <h1 className="mt-10 text-2xl font-bold">
        {versi ? 'Ada versi baru Gethok Tular' : 'Halaman ini belum bisa ditampilkan'}
      </h1>
      <p className="mt-2 text-batu">
        {versi
          ? 'Aplikasi baru saja diperbarui. Muat ulang untuk memakai versi terbaru.'
          : 'Coba muat ulang. Bila masih gagal, buka status gunung api dari beranda.'}
      </p>
      <div className="mt-6 flex flex-wrap gap-3">
        <button type="button" className="btn" onClick={() => window.location.reload()}>
          Muat ulang
        </button>
        <a href={import.meta.env.BASE_URL} className="btn-secondary">
          Ke beranda
        </a>
      </div>
    </div>
  )
}
