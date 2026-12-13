const DIRECTIONS: [string, number, string][] = [
  ['north-northeast', 22.5, 'Utara–timur laut'], ['east-northeast', 67.5, 'Timur–timur laut'],
  ['east-southeast', 112.5, 'Timur–tenggara'], ['south-southeast', 157.5, 'Selatan–tenggara'],
  ['south-southwest', 202.5, 'Selatan–barat daya'], ['west-southwest', 247.5, 'Barat–barat daya'],
  ['west-northwest', 292.5, 'Barat–barat laut'], ['north-northwest', 337.5, 'Utara–barat laut'],
  ['northeast', 45, 'Timur laut'], ['southeast', 135, 'Tenggara'], ['southwest', 225, 'Barat daya'], ['northwest', 315, 'Barat laut'],
  ['north', 0, 'Utara'], ['east', 90, 'Timur'], ['south', 180, 'Selatan'], ['west', 270, 'Barat'],
]
const INDONESIAN: Record<string, number> = { utara: 0, 'timur laut': 45, timur: 90, tenggara: 135, selatan: 180, 'barat daya': 225, barat: 270, 'barat laut': 315 }

/** Hanya arah eksplisit dari laporan; tidak menghitung atau memprediksi arah abu. */
export function ashDirection(source: string | null | undefined): { bearing: number; label: string } | null {
  if (!source) return null
  let value = source.trim().toLowerCase().replace(/[–—]/g, '-')
  if (value in INDONESIAN) return { bearing: INDONESIAN[value], label: value.charAt(0).toUpperCase() + value.slice(1) }
  const phrase = value.match(/\bash cloud (?:is )?(?:moving|drifting) (?:to(?: the)?|towards?) ([^.\n;]+)/)
  if (phrase) value = phrase[1].trim()
  // Beberapa arah atau kalimat bersyarat tidak dipadatkan menjadi satu panah.
  value = value.replace(/\.$/, '').replace(/\bnorth east\b/g, 'northeast').replace(/\bsouth east\b/g, 'southeast').replace(/\bsouth west\b/g, 'southwest').replace(/\bnorth west\b/g, 'northwest')
  const direction = DIRECTIONS.find(([name]) => value === name)
  return direction ? { bearing: direction[1], label: direction[2] } : null
}
