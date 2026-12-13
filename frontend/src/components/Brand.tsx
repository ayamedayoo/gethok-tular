import { Link } from 'react-router'

export function Brand({ to = '/', inverse = false }: { to?: string; inverse?: boolean }) {
  return (
    <Link
      to={to}
      className="inline-flex shrink-0 items-center gap-2.5 rounded-kontrol"
      aria-label="Gethok Tular, beranda"
    >
      <img src={`${import.meta.env.BASE_URL}favicon.svg`} width="36" height="36" alt="" className={inverse ? 'rounded-kontrol ring-1 ring-white/25' : ''} />
      <span className={`text-[18px] font-bold tracking-[-0.045em] ${inverse ? 'text-kertas' : 'text-basal'}`}>Gethok Tular</span>
    </Link>
  )
}
