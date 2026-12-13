import type { VolcanoLevel, VolcanoSummary } from '../../../api/types'
import { byLevelThenName } from '../../../lib/levels'

export type LevelGroup = { level: VolcanoLevel | null; levelText: string; items: VolcanoSummary[] }

/**
 * Kelompok per teks level apa adanya dari sumber (bukan dari tabel kita), urut level tertinggi dulu.
 * Kalau sumber menulis teks berbeda untuk angka yang sama, keduanya tampil sebagai kelompok sendiri.
 */
export function groupByLevel(list: VolcanoSummary[]): LevelGroup[] {
  const groups = new Map<string, LevelGroup>()
  for (const v of [...list].sort(byLevelThenName)) {
    const key = `${v.level}|${v.level_text}`
    const g = groups.get(key)
    if (g) g.items.push(v)
    else groups.set(key, { level: v.level, levelText: v.level_text, items: [v] })
  }
  return [...groups.values()]
}

const fold = (s: string) =>
  s
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()

/** Cocokkan nama, provinsi, atau kode gunung; "lewo" menemukan Lewotobi dan Ili Lewotolok. */
export function matchVolcano(v: VolcanoSummary, query: string) {
  const q = fold(query.trim())
  if (!q) return true
  return [v.name, v.province ?? '', v.code].some((s) => fold(s).includes(q))
}

export function countByLevel(list: VolcanoSummary[]) {
  const counts: Record<VolcanoLevel, number> = { 1: 0, 2: 0, 3: 0, 4: 0 }
  for (const v of list) if (v.level !== null) counts[v.level]++
  return counts
}
