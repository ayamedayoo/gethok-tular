import type { Role } from '../../../api/types'

export const SAINS_TABS: { to: string; label: string; roles: Role[] }[] = [
  { to: '/ops/sains/abu', label: 'Hujan abu', roles: ['bpbd', 'desa', 'pengamat'] },
  { to: '/ops/sains/lahar', label: 'Lahar', roles: ['bpbd', 'desa', 'pengamat'] },
  { to: '/ops/sains/guncangan', label: 'Guncangan gempa', roles: ['bpbd', 'desa', 'pengamat'] },
  { to: '/ops/sains/rantai', label: 'Rantai bahaya', roles: ['bpbd'] },
  { to: '/ops/sains/helicorder', label: 'Helicorder', roles: ['bpbd', 'pengamat'] },
  { to: '/ops/sains/sar', label: 'Radar SAR', roles: ['bpbd', 'pengamat'] },
]

export type ExtraSource = { source: string; license?: string; url?: string; used_for?: string; fetched_at?: string | null }

export const BASEMAP_SOURCES: ExtraSource[] = [
  { source: '© OpenStreetMap contributors (peta dasar OpenFreeMap)', license: 'ODbL', url: 'https://www.openstreetmap.org/copyright' },
  { source: 'Copernicus Sentinel-2 (EOX Cloudless 2016)', license: 'CC BY 4.0', url: 'https://cloudless.eox.at' },
]

export const ABU_COLORS = { tipis: '#d8d2c4', sedang: '#9c9184', tebal: '#4a4239' } as const

/** Warna intensitas MMI (skala abu-biru netral, bukan warna level gunung api). */
export const MMI_COLORS = ['#e8eef3', '#e8eef3', '#c9dbe8', '#9cc3dc', '#6aa6cc', '#3f86b8', '#2a6696', '#1d4a70', '#13324d', '#0b1a24']

export const pct = (v: number) => `${(v * 100).toLocaleString('id-ID', { maximumFractionDigits: 1 })}%`
export const num = (v: number, d = 1) => v.toLocaleString('id-ID', { maximumFractionDigits: d })
