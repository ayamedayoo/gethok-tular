import { ArrowDown, ArrowRight, MapPin, Mountain, RadioTower, TriangleAlert } from 'lucide-react'
import { Link } from 'react-router'
import { useVolcanoDetails } from '../../../api/queries'
import type { VolcanoSummary } from '../../../api/types'
import { LevelBlock } from '../../../components/LevelBadge'
import { byLevelThenName } from '../../../lib/levels'

export function Highlights({ volcanoes, total, onWatch, onAll }: { volcanoes: VolcanoSummary[]; total: number; onWatch: () => void; onAll: () => void }) {
  const top = volcanoes.filter((v): v is VolcanoSummary & { level: 3 | 4 } => v.level === 3 || v.level === 4).sort(byLevelThenName)
  const details = useVolcanoDetails(top.map((v) => v.code))
  const watching = volcanoes.filter((v) => v.level === 2).length

  return (
    <section aria-labelledby="judul-perhatian" className="flex flex-col rounded-panel border border-garis bg-kertas lg:h-[551px]">
      <div className="flex items-center gap-3 rounded-t-[7px] bg-basal px-4 py-4 text-white sm:px-5">
        <span className="grid size-10 shrink-0 place-items-center rounded-kontrol bg-white/10 text-mint">
          <RadioTower className="size-5" aria-hidden="true" />
        </span>
        <div>
          <h2 id="judul-perhatian" className="text-[22px] leading-tight font-bold tracking-[-0.035em]">Siaga &amp; Awas</h2>
          <p className="mt-0.5 text-xs font-medium text-white/80">{top.length} gunung berstatus Level III atau IV</p>
        </div>
      </div>

      {top.length ? (
        <ul className="grid content-start gap-2.5 p-3.5 sm:p-4 lg:min-h-0 lg:overflow-y-auto">
          {top.map((v, i) => {
            const d = details[i]?.data?.data
            const radius = d?.zone_mismatch?.var_radius_km ?? (d?.official_zone?.RADUM != null ? d.official_zone.RADUM / 1000 : null)
            return (
              <li key={v.code}>
                <Link to={`/gunung/${v.code}`} className="group grid gap-2.5 rounded-panel border border-garis px-3 py-3 hover:border-nila hover:bg-abu">
                  <div className="flex items-center gap-2.5">
                    <LevelBlock level={v.level} size="sm" />
                    <span className="min-w-0 flex-1">
                      <span className="block text-[17px] leading-tight font-bold tracking-[-0.03em]">{v.name}</span>
                      <span className="mt-px block text-xs font-medium text-batu">{v.level_text}</span>
                    </span>
                    <ArrowRight className="size-4 shrink-0 text-nila" aria-hidden="true" />
                  </div>
                  {(v.province || radius != null) && (
                    <div className="flex items-center gap-2 border-t border-garis pt-2">
                      {v.province && <span className="inline-flex flex-1 items-start gap-1 text-xs leading-snug text-batu"><MapPin className="mt-px size-3 shrink-0" aria-hidden="true" />{v.province}</span>}
                      {radius != null && (
                        <span className="ml-auto shrink-0 text-right">
                          <span className="tabular block text-[17px] leading-none font-bold">{radius} km</span>
                          <span className="text-[10px] font-medium text-batu">{d?.zone_mismatch ? 'radius di VAR' : 'radius zona'}</span>
                        </span>
                      )}
                    </div>
                  )}
                </Link>
              </li>
            )
          })}
        </ul>
      ) : (
        <p className="m-4 flex items-center gap-3 rounded-panel border border-garis bg-abu p-3 text-sm font-medium text-batu">
          <Mountain className="size-5 shrink-0 text-nila" aria-hidden="true" />
          Belum ada gunung berstatus Siaga atau Awas di daftar saat ini.
        </p>
      )}

      <div className="mt-auto grid gap-2.5 px-3.5 pb-3.5 sm:px-4 sm:pb-4">
        {watching > 0 && (
          <button type="button" onClick={onWatch} className="flex min-h-11 w-full items-center gap-2.5 rounded-kontrol border border-level-2/65 bg-level-2-muda px-3 py-2 text-left text-[13px] font-medium text-level-2-teks hover:border-basi">
            <TriangleAlert className="size-4 shrink-0" aria-hidden="true" />
            <span className="flex-1"><strong>{watching} gunung</strong> berstatus Waspada</span>
            <ArrowRight className="size-3.5" aria-hidden="true" />
          </button>
        )}
        <button type="button" onClick={onAll} className="flex min-h-11 items-center justify-between gap-2 rounded-kontrol bg-nila px-3 text-left text-sm font-semibold text-white hover:bg-nila-tua">
          Semua {total} gunung
          <ArrowDown className="size-4" aria-hidden="true" />
        </button>
      </div>
    </section>
  )
}
