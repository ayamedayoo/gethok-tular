const MMI = [
  'I',
  'II',
  'III',
  'IV',
  'V',
  'VI',
  'VII',
  'VIII',
  'IX',
  'X',
  'XI',
  'XII',
]

/** Hanya membaca kelas yang benar-benar ditulis pada respons sumber. */
export function movementLevel(value: string | null | undefined): number | null {
  return (
    ({ rendah: 0, menengah: 1, tinggi: 2 } as Record<string, number>)[
      value?.trim().toLocaleLowerCase('id') ?? ''
    ] ?? null
  )
}

export function mmiRange(
  value: string | null | undefined,
): { min: number; max: number; label: string } | null {
  if (!value) return null
  const match =
    value.match(/\b([IVX]+)\s*[-–]\s*([IVX]+)\s+MMI\b/i) ??
    value.match(/\b([IVX]+)\s+MMI\b/i)
  if (!match) return null
  const first = MMI.indexOf(match[1].toUpperCase()) + 1
  const last = MMI.indexOf((match[2] ?? match[1]).toUpperCase()) + 1
  if (!first || !last || first > last) return null
  return {
    min: first,
    max: last,
    label: `${MMI[first - 1]}${first === last ? '' : '–' + MMI[last - 1]} MMI`,
  }
}

export function sourceThreats(value: string): { key: string; text: string }[] {
  return [
    'awan panas',
    'aliran lava',
    'guguran batu pijar',
    'gas beracun',
    'lontaran batu pijar',
  ].flatMap((key) => {
    const match = value.match(new RegExp(key, 'i'))
    if (!match) return []
    const clause =
      value
        .slice(0, match.index)
        .split(/[.;,\n]/)
        .pop() ?? ''
    if (/\b(tidak|tanpa|nihil|belum)\b/i.test(clause)) return []
    return [{ key, text: match[0] }]
  })
}

export const MMI_LABELS = MMI
