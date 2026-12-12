import { Link } from 'react-router'
import { Brand } from '../components/Brand'

export default function NotFoundPage() {
  return (
    <div className="mx-auto flex min-h-dvh max-w-md flex-col justify-center px-5">
      <Brand />
      <span className="mt-10 text-7xl font-black tracking-tighter text-navy">
        404
      </span>
      <h1 className="mt-4 text-2xl font-bold">Halaman tidak ditemukan</h1>
      <p className="mt-2 text-batu">
        Alamat ini tidak ada di Gethok Tular. Mungkin tautannya terpotong.
      </p>
      <Link to="/" className="btn mt-6">
        Kembali ke status gunung api
      </Link>
    </div>
  )
}
