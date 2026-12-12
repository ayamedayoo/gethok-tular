import { Link } from 'react-router'
import { Brand } from '../components/Brand'

export default function NotFoundPage() {
  return (
    <div className="mx-auto flex min-h-dvh max-w-md flex-col justify-center px-5">
      <Brand />
      <h1 className="mt-8 text-2xl font-bold">Halaman tidak ditemukan</h1>
      <p className="mt-2 text-batu">Alamat ini tidak ada di Gethok Tular. Mungkin tautannya terpotong.</p>
      <Link to="/" className="mt-6 font-semibold text-nila hover:underline">
        Kembali ke status gunung api
      </Link>
    </div>
  )
}
