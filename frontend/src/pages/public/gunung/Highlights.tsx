import { ChevronRight, TriangleAlert } from 'lucide-react'
import { Link } from 'react-router'
import { useVolcanoDetails } from '../../../api/queries'
import type { VolcanoSummary } from '../../../api/types'
import { LevelBlock } from '../../../components/LevelBadge'
import { LEVEL_STYLE } from '../../../lib/levels'
import { formatRelatif } from '../../../lib/time'

/**
 * Gunung berstatus Siaga atau Awas ditampilkan lebih dulu, lengkap dengan rekomendasi VAR
 * terbaru, supaya warga tahu apa yang harus dilakukan tanpa membuka detail.
 */
export function Highlights({ volcanoes, className = '' }: { volcanoes: VolcanoSummary[]; className?: string }) {
  const top = volcanoes.filter((v) => v.level >= 3).sort((a, b) => b.level - a.level || a.name.localeCompare(b.name, 'id'))
  const details = useVolcanoDetails(top.map((v) => v.code))

  if (top.length === 0) return null

  return (
    <section aria-labelledby="judul-perhatian" className={className}>
      <h2 id="judul-perhatian" className="text-[17px] font-bold tracking-[-0.01em]">
        Perlu perhatian
      </h2>
      <p className="mt-0.5 text-[13.5px] text-batu">Gunung berstatus Siaga atau Awas dan rekomendasi terbarunya.</p>
      <ul className="mt-3 space-y-3">
        {top.map((v, i) => {
          const d = details[i]?.data?.data
          const style = LEVEL_STYLE[v.level]
          const mismatch = d?.zone_mismatch
          const radius = mismatch ? mismatch.var_radius_km : d?.official_zone?.RADUM != null ? d.official_zone.RADUM / 1000 : null
          return (
            <li key={v.code}>
              <Link
                to={`/gunung/${v.code}`}
                className="group block overflow-hidden rounded-panel border border-garis bg-kertas shadow-[0_1px_2px_rgb(31_35_40/0.06)] transition-[border-color,box-shadow] duration-150 hover:border-garis-kuat hover:shadow-apung"
              >
                <div className={`flex items-center gap-3 p-3 ${style.soft}`}>
                  <LevelBlock level={v.level} size="md" />
                  <div className="min-w-0 flex-1">
                    <p className="text-[18px] leading-tight font-bold tracking-[-0.01em]">{v.name}</p>
                    <p className="mt-0.5 text-[13.5px] font-semibold">{v.level_text}</p>
                    {v.province && <p className="text-[12.5px] leading-snug text-batu">{v.province}</p>}
                  </div>
                  <ChevronRight className="size-5 shrink-0 text-batu transition-transform duration-150 group-hover:translate-x-0.5" aria-hidden="true" />
                </div>
                <div className="px-4 pt-3 pb-3.5">
                  {d?.var_latest ? (
                    <>
                      {radius != null && (
                        <p className="mb-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-[13px]">
                          <span className="tabular rounded-kecil bg-basal px-2 py-0.5 text-[14px] font-bold text-kertas">{radius} km</span>
                          {mismatch ? (
                            <span className="inline-flex items-center gap-1 font-semibold text-level-3-teks">
                              <TriangleAlert className="size-3.5" aria-hidden="true" />
                              rekomendasi terbaru, berbeda dengan zona di peta
                            </span>
                          ) : (
                            <span className="text-batu">dari puncak, sesuai zona resmi</span>
                          )}
                        </p>
                      )}
                      <p className="teks-verbatim line-clamp-3 text-[14.5px] leading-relaxed">{d.var_latest.recommendation}</p>
                      <p className="mt-1.5 text-[12.5px] text-batu">
                        Rekomendasi PVMBG dari laporan VAR {formatRelatif(d.var_latest.issued_at)}
                      </p>
                    </>
                  ) : (
                    <div aria-hidden="true" className="space-y-2 py-1">
                      <div className="h-3 w-full animate-pulse rounded bg-abu-2" />
                      <div className="h-3 w-4/5 animate-pulse rounded bg-abu-2" />
                    </div>
                  )}
                </div>
              </Link>
            </li>
          )
        })}
      </ul>
    </section>
  )
}
