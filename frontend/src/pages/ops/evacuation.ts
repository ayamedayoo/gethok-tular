import type { DusunProgress } from '../../api/types'

export function dusunKey(dusun: DusunProgress) {
  return `${dusun.desa}/${dusun.name}`
}

export function percentage(current: number, total: number) {
  return total > 0 ? Math.max(0, Math.min(100, Math.round(current / total * 100))) : 0
}
