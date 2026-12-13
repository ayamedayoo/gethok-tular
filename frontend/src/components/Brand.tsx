import { Link } from 'react-router'

/** Tanda Gethok Tular: kentongan dengan celahnya, dan tiga pukulan titir. */
export function BrandMark({
  className = 'size-7',
  inverse = false,
}: {
  className?: string
  inverse?: boolean
}) {
  return (
    <svg viewBox="0 0 28 28" className={className} aria-hidden="true">
      <rect x="5" y="3" width="9" height="22" rx="4.5" fill="currentColor" />
      <rect
        x="8.75"
        y="8"
        width="1.5"
        height="12"
        rx="0.75"
        fill={inverse ? 'var(--color-nila)' : 'var(--color-abu)'}
      />
      <path
        d="M18 9.5h4M18 14h6.5M18 18.5h4"
        stroke="currentColor"
        strokeWidth="2.2"
        strokeLinecap="round"
      />
    </svg>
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
