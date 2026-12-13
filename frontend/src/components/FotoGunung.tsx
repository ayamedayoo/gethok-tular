import { Mountain } from 'lucide-react'
import { kreditFoto } from '../lib/fotoGunung'

const BASE = import.meta.env.BASE_URL

/**
 * Foto gunung dari Wikimedia Commons (dicocokkan lewat ID Smithsonian GVP).
 * Gunung tanpa foto berlisensi terbuka diberi latar polos dengan ikon gunung.
 */
export function FotoGunung({
  code,
  name,
  ukuran = 'besar',
  className = '',
}: {
  code: string
  name: string
  ukuran?: 'kecil' | 'besar'
  className?: string
}) {
  const k = kreditFoto(code)
  if (!k) {
    return (
      <span
        className={`foto-gunung foto-gunung-kosong ${className}`}
        role="img"
        aria-label={`Belum ada foto ${name}`}
      >
        <Mountain aria-hidden="true" />
      </span>
    )
  }
  const c = code.toUpperCase()
  return (
    <img
      className={`foto-gunung ${className}`}
      src={`${BASE}gunung/${ukuran === 'kecil' ? 'kecil/' : ''}${c}.webp`}
      alt={ukuran === 'kecil' ? '' : `Foto Gunung ${name}`}
      loading="lazy"
      decoding="async"
      width={ukuran === 'kecil' ? 160 : 960}
      height={ukuran === 'kecil' ? 160 : 540}
    />
  )
}
