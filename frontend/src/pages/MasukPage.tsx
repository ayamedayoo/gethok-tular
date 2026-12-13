import { LoaderCircle } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router'
import { ApiError } from '../api/client'
import { API_MODE } from '../api/config'
import type { Role } from '../api/types'
import { useAuth } from '../auth/context'
import { Brand } from '../components/Brand'
import { MockBanner } from '../components/MockBanner'
import { useJudulHalaman } from '../lib/judul'

const HOME: Record<Role, string> = {
  admin: '/ops',
  bpbd: '/ops',
  desa: '/ops',
  posko: '/ops/posko',
  pengamat: '/ops',
}

const AKUN_CONTOH = [
  { username: 'juri_id', peran: 'Dewan juri', tugas: 'Semua menu dan semua wilayah, setara admin, untuk penilaian.' },
  { username: 'bpbd.sleman', peran: 'Operator BPBD', tugas: 'Pantau wilayah, kirim kabar, atur zona, posko, logistik, dan kanal SMS/WA.' },
  { username: 'desa.glagaharjo', peran: 'Perangkat desa', tugas: 'Absen evakuasi warga desa, jemput warga rentan, lapor kerusakan.' },
  { username: 'posko.kepuharjo', peran: 'Petugas posko', tugas: 'Catat pengungsi yang tiba di barak dan kebutuhan logistiknya.' },
  { username: 'pengamat', peran: 'Pengamat', tugas: 'Baca analisis sains dan estimasi (abu, lahar, guncangan, helicorder).' },
  { username: 'admin', peran: 'Admin', tugas: 'Semua menu, termasuk mode simulasi untuk latihan.' },
]

function safeNext(raw: string | null) {
  // Hanya izinkan path internal, supaya parameter tidak bisa dipakai untuk mengalihkan ke situs lain.
  return raw && raw.startsWith('/ops') && !raw.startsWith('//') ? raw : null
}

export default function MasukPage() {
  const { user, ready, login } = useAuth()
  useJudulHalaman()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  if (ready && user)
    return (
      <Navigate
        to={safeNext(params.get('lanjut')) ?? HOME[user.role]}
        replace
      />
    )

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!username.trim() || !password) {
      setError('Isi nama pengguna dan kata sandi.')
      return
    }
    await masuk(username.trim(), password)
  }

  async function masuk(nama: string, sandi: string) {
    setBusy(true)
    setError(null)
    try {
      const u = await login(nama, sandi)
      navigate(safeNext(params.get('lanjut')) ?? HOME[u.role], {
        replace: true,
      })
    } catch (err) {
      setError(
        err instanceof ApiError && err.status === 429
          ? 'Terlalu banyak percobaan. Coba lagi dalam beberapa menit.'
          : err instanceof ApiError && err.status === 401
            ? 'Nama pengguna atau kata sandi salah.'
            : 'Tidak bisa masuk sekarang. Periksa koneksi lalu coba lagi.',
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-dvh flex-col">
      <MockBanner />
      <div className="grid flex-1 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
        <section className="login-aside hidden flex-col justify-between bg-navy px-12 py-10 text-navy-100 lg:flex">
          <div>
            <Brand inverse />
          </div>
          <div className="max-w-md">
            <p className="text-[28px] leading-tight font-semibold text-kertas">
              Rekomendasi PVMBG sampai ke warga, dan pelaksanaannya bisa
              dipantau.
            </p>
            <div className="login-capabilities">
              <span>
                01 <b>Pantau zona dan wilayah</b>
              </span>
              <span>
                02 <b>Catat pelaksanaan evakuasi</b>
              </span>
              <span>
                03 <b>Koordinasikan petugas posko</b>
              </span>
            </div>
          </div>
          <p className="text-[13px]">
            Gethok Tular bukan kanal peringatan resmi PVMBG.
          </p>
        </section>

        <section className="flex items-start justify-center px-5 py-10 sm:items-center">
          <div className="login-form w-full max-w-sm">
            <div className="lg:hidden">
              <Brand />
            </div>
            <h1 className="mt-8 text-2xl font-bold tracking-[-0.015em] lg:mt-0">
              Masuk sebagai petugas
            </h1>
            <p className="mt-2 text-[15px] text-batu">
              Warga tidak perlu akun.{' '}
              <Link
                to="/"
                className="font-medium text-nila underline-offset-2 hover:underline"
              >
                Lihat status gunung api
              </Link>
            </p>

            <form onSubmit={submit} className="mt-8 space-y-5" noValidate>
              <div>
                <label htmlFor="username" className="block text-sm font-medium">
                  Nama pengguna
                </label>
                <input
                  id="username"
                  name="username"
                  autoComplete="username"
                  autoCapitalize="none"
                  spellCheck={false}
                  maxLength={64}
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="mt-1.5 block w-full rounded-kontrol border border-garis-kuat bg-kertas px-3 py-2.5 text-[15px] outline-none focus:border-nila focus:ring-2 focus:ring-nila/25"
                />
              </div>
              <div>
                <label htmlFor="password" className="block text-sm font-medium">
                  Kata sandi
                </label>
                <input
                  id="password"
                  name="password"
                  type="password"
                  autoComplete="current-password"
                  maxLength={128}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="mt-1.5 block w-full rounded-kontrol border border-garis-kuat bg-kertas px-3 py-2.5 text-[15px] outline-none focus:border-nila focus:ring-2 focus:ring-nila/25"
                />
              </div>

              {error && (
                <p role="alert" className="notice">
                  {error}
                </p>
              )}

              <button type="submit" disabled={busy} className="btn w-full">
                {busy && (
                  <LoaderCircle
                    className="size-4 animate-spin"
                    aria-hidden="true"
                  />
                )}
                {busy ? 'Memeriksa…' : 'Masuk'}
              </button>
            </form>

            {API_MODE === 'mock' && (
              <div className="mt-8">
                <p className="text-[14px] font-bold text-basal">
                  Coba sebagai petugas (data contoh)
                </p>
                <p className="mt-0.5 text-[13px] text-batu">
                  Ketuk satu peran untuk langsung masuk dan mencoba menunya.
                </p>
                <ul className="mt-3 grid gap-2">
                  {AKUN_CONTOH.map((a) => (
                    <li key={a.username}>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => {
                          setUsername(a.username)
                          setPassword('contoh')
                          void masuk(a.username, 'contoh')
                        }}
                        className="flex min-h-[56px] w-full flex-col items-start rounded-kontrol border border-garis px-3 py-2 text-left hover:border-navy hover:bg-abu"
                      >
                        <span className="text-[14px] font-bold text-navy">
                          {a.peran} <code className="ml-1 text-[12px] font-normal text-batu">{a.username}</code>
                        </span>
                        <span className="text-[13px] leading-snug text-batu">{a.tugas}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  )
}
