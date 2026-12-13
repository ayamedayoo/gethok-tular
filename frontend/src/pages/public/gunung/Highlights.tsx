import { ChevronRight, TriangleAlert } from 'lucide-react'
import { Link } from 'react-router'
import { useVolcanoDetails } from '../../../api/queries'
import type { VolcanoSummary } from '../../../api/types'
import { FotoGunung } from '../../../components/FotoGunung'
import { kreditFoto, teksKredit } from '../../../lib/fotoGunung'
import { LevelBlock } from '../../../components/LevelBadge'

export function Highlights({
  volcanoes,
  className = '',
}: {
  volcanoes: VolcanoSummary[]
  className?: string
}) {
  const top = volcanoes
    .filter((v) => v.level >= 3)
    .sort(
      (a, b) =>
        b.level - a.level ||
        Number(b.code === 'MER') - Number(a.code === 'MER') ||
        a.name.localeCompare(b.name, 'id'),
    )
  const details = useVolcanoDetails(top.map((v) => v.code))
  if (!top.length) return null
  return (
    <section aria-labelledby="judul-perhatian" className={className}>
      <div className="mb-4 flex items-center justify-between gap-3">
        <h2
          id="judul-perhatian"
          className="text-[23px] font-extrabold tracking-tight"
        >
          Siaga &amp; Awas
        </h2>
        <a
          href="#semua-gunung"
          className="flex min-h-11 items-center text-sm font-bold"
        >
          Semua {volcanoes.length}
        </a>
      </div>
      <ul className="grid gap-3 md:grid-cols-2">
        {top.map((v, i) => {
          const d = details[i]?.data?.data
          const radius =
            d?.zone_mismatch?.var_radius_km ??
            (d?.official_zone?.RADUM != null
              ? d.official_zone.RADUM / 1000
              : null)
          const kredit = kreditFoto(v.code)
          return (
            <li key={v.code}>
              <Link className="highlight-card lift" to={`/gunung/${v.code}`}>
                <figure className="highlight-foto">
                  <FotoGunung code={v.code} name={v.name} />
                  {kredit && <figcaption>{teksKredit(kredit)}</figcaption>}
                </figure>
                <div className="flex items-center gap-3">
                  <LevelBlock level={v.level} size="md" />
                  <div className="min-w-0 flex-1">
                    <h3 className="text-[19px] font-extrabold leading-tight">
                      {v.name}
                    </h3>
                    <p className="mt-1 text-sm text-batu">{v.level_text}</p>
                  </div>
                  {radius != null && (
                    <div className="shrink-0 text-right">
                      <strong className="text-[23px] font-extrabold">
                        {radius} km
                      </strong>
                      <p className="text-[10px] text-batu">rekomendasi</p>
                    </div>
                  )}
                  <ChevronRight
                    className="size-4 shrink-0 text-batu"
                    aria-hidden="true"
                  />
                </div>
                {d?.zone_mismatch && (
                  <p className="mt-3 flex gap-2 text-xs font-semibold text-berubah">
                    <TriangleAlert
                      className="size-4 shrink-0"
                      aria-hidden="true"
                    />
                    Rekomendasi terbaru berbeda dengan zona di peta.
                  </p>
                )}
              </Link>
            </li>
          )
        })}
      </ul>
    </section>
  )
}
