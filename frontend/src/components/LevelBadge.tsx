import type { VolcanoLevel } from '../api/types'
import { LEVEL_STYLE, ROMAWI } from '../lib/levels'

/**
 * Blok level: angka Romawi besar di atas warna level, seperti papan rambu.
 * Warna tidak pernah berdiri sendiri; teks level verbatim selalu ikut di sekitarnya.
 */
export function LevelBlock({
  level,
  size = 'md',
}: {
  level: VolcanoLevel | 0
  size?: 'sm' | 'md' | 'lg'
}) {
  const dims = {
    sm: 'h-9 w-11 text-[17px] rounded-kecil',
    md: 'h-14 w-[60px] text-[26px] rounded-[6px]',
    lg: 'h-20 w-[88px] text-[40px] rounded-kontrol',
  }[size]
  return (
    <span
      aria-hidden="true"
      className={`inline-grid shrink-0 place-items-center font-extrabold leading-none tracking-[-0.02em] ${LEVEL_STYLE[level].fill} ${dims}`}
    >
      {ROMAWI[level]}
    </span>
  )
}

/** Label level ringkas: blok kecil + teks verbatim dari sumber. */
export function LevelPill({
  level,
  text,
}: {
  level: VolcanoLevel | 0
  text: string
}) {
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
