import { Link } from 'react-router'

/** Logo Gethok Tular: gunung api, sinyal siar, dan garis seismik. Varian terang untuk latar gelap. */
export function BrandMark({
  className = 'size-9',
  inverse = false,
}: {
  className?: string
  inverse?: boolean
}) {
  return (
    <img
      src={`${import.meta.env.BASE_URL}brand/${inverse ? 'mark-terang' : 'mark'}.png`}
      alt=""
      width={36}
      height={36}
      className={`${className} shrink-0 object-contain`}
      decoding="async"
    />
  )
}

export function Brand({
  to = '/',
  inverse = false,
}: {
  to?: string
  inverse?: boolean
}) {
  return (
    <Link
      to={to}
      className={`nav-option inline-flex min-h-11 shrink-0 items-center gap-2 rounded-kontrol ${inverse ? 'text-kertas' : 'text-nila'}`}
      aria-label="Gethok Tular, beranda"
    >
      <BrandMark inverse={inverse} />
      <span
        className={`whitespace-nowrap text-[17px] font-bold tracking-[-0.01em] ${inverse ? 'text-kertas' : 'text-basal'}`}
      >
        Gethok Tular
      </span>
    </Link>
  )
}
