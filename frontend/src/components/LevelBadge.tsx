import { Radar, ShieldCheck, Siren, TriangleAlert } from 'lucide-react'
import type { VolcanoLevel } from '../api/types'
import { LEVEL_STYLE, ROMAWI } from '../lib/levels'

const STATUS_ICON = { 1: ShieldCheck, 2: Radar, 3: TriangleAlert, 4: Siren }

/**
 * Blok level: angka Romawi besar di atas warna level, seperti papan rambu.
 * Warna tidak pernah berdiri sendiri; teks level verbatim selalu ikut di sekitarnya.
 */
export function LevelBlock({ level, size = 'md' }: { level: VolcanoLevel; size?: 'sm' | 'md' | 'lg' }) {
  const dims = {
    sm: 'h-10 w-11 text-[11px]',
    md: 'h-14 w-[60px] text-sm',
    lg: 'h-20 w-20 text-xl',
  }[size]
  const Icon = STATUS_ICON[level]
  const iconSize = { sm: 'size-3.5', md: 'size-5', lg: 'size-7' }[size]
  return (
    <span
      aria-hidden="true"
      className={`inline-flex shrink-0 flex-col items-center justify-center gap-0.5 rounded-kontrol border font-bold leading-none text-basal ${LEVEL_STYLE[level].soft} ${LEVEL_STYLE[level].ring} ${dims}`}
    >
      <Icon className={iconSize} strokeWidth={1.8} aria-hidden="true" />
      {ROMAWI[level]}
    </span>
  )
}

/** Label level ringkas: blok kecil + teks verbatim dari sumber. */
export function LevelPill({ level, text }: { level: VolcanoLevel; text: string }) {
  return (
    <span className="inline-flex items-center gap-2 text-sm font-semibold">
      <span
        aria-hidden="true"
        className={`inline-grid h-6 min-w-8 place-items-center rounded-kecil px-1.5 text-[13px] font-extrabold ${LEVEL_STYLE[level].fill}`}
      >
        {ROMAWI[level]}
      </span>
      <span>{text}</span>
    </span>
  )
}
