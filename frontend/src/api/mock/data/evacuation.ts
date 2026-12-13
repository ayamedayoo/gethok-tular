import type { Checkin, DamageReport, DusunProgress, HazardZone, HouseholdRow, MeshReport, RoadBlock, Shelter } from '../../types'
import { segmentAt } from '../geo'

export const DEMO_TIME = '2026-12-12T02:12:00Z'
export const RECOMMENDATION = 'Masyarakat agar tidak melakukan kegiatan apa pun di daerah potensi bahaya dalam radius 7 km dari puncak Gunung Merapi.'
export const COUNT_LABEL = 'Angka ini dihitung Gethok Tular dari data check-in dan laporan petugas, bukan data resmi PVMBG.'

// Titik referensi dari OpenStreetMap. Nama dusun mengikuti skenario latihan.
export const VILLAGES: DusunProgress[] = [
  { name: 'Kalitengah Lor', desa: 'Glagaharjo', lat: -7.5838586, lng: 110.4577446, households: 65, people: 215, safe: 65, self_evacuated: 0, must_move: 0, vulnerable_waiting: 0, is_new: false, done_at: '2026-12-12T03:58:00Z' },
  { name: 'Kalitengah Kidul', desa: 'Glagaharjo', lat: -7.5913881, lng: 110.4582166, households: 95, people: 314, safe: 80, self_evacuated: 0, must_move: 0, vulnerable_waiting: 4, is_new: false, done_at: null },
  { name: 'Srunen', desa: 'Glagaharjo', lat: -7.6016399, lng: 110.4609847, households: 100, people: 330, safe: 71, self_evacuated: 0, must_move: 0, vulnerable_waiting: 6, is_new: false, done_at: null },
  { name: 'Kinahrejo', desa: 'Umbulharjo', lat: -7.5840341, lng: 110.4433626, households: 85, people: 281, safe: 32, self_evacuated: 0, must_move: 5, vulnerable_waiting: 8, is_new: true, done_at: null },
  { name: 'Pangukrejo', desa: 'Umbulharjo', lat: -7.5992684, lng: 110.4406643, households: 41, people: 132, safe: 9, self_evacuated: 0, must_move: 0, vulnerable_waiting: 5, is_new: true, done_at: null },
  { name: 'Petung', desa: 'Kepuharjo', lat: -7.602714, lng: 110.449065, households: 34, people: 116, safe: 3, self_evacuated: 0, must_move: 0, vulnerable_waiting: 4, is_new: true, done_at: null },
]

const NAMES = ['Suparno', 'Tukiyem', 'Sumardi', 'Wagiman', 'Sarinah', 'Giyanto', 'Painem', 'Rudi Hartono', 'Ngatini']
export function seedHouseholds(): HouseholdRow[] {
  return VILLAGES.flatMap((v, vi) => Array.from({ length: v.households }, (_, i) => ({
    id: `kk-${vi}-${i}`, code: `GT-${vi + 1}-${String(i + 1).padStart(3, '0')}`,
    head_name: `${NAMES[(i + vi) % NAMES.length]} ${i + 1}`, dusun: v.name,
    members: Math.floor(v.people / v.households) + (i < v.people % v.households ? 1 : 0),
    status: i < v.safe ? 'aman' : i < v.safe + v.must_move ? 'perlu_pindah' : 'belum',
    shelter_name: i < v.safe ? 'Barak Pengungsian Wukirsari' : i < v.safe + v.must_move ? 'Barak Glagaharjo' : null,
    vulnerable: i >= v.safe && i < v.safe + v.vulnerable_waiting ? [{ name: NAMES[i % NAMES.length], category: i % 2 ? 'lansia' : 'disabilitas', priority: 3, picked_up_at: null }] : [],
  })))
}

export const SHELTERS: Shelter[] = [
  { id: 'wukirsari', name: 'Barak Pengungsian Wukirsari', lat: -7.6581057, lng: 110.4441981, capacity: 400, occupied: 186, region_id: '3404170', facilities: { toilet: true, dapur: true, ramah_disabilitas: true }, is_assembly_point: false, in_zone: false },
  { id: 'argomulyo', name: 'Balai Desa Argomulyo', lat: -7.6704915, lng: 110.4623034, capacity: 400, occupied: 368, region_id: '3404170', facilities: { toilet: true, dapur: true, ramah_disabilitas: false }, is_assembly_point: false, in_zone: false },
  { id: 'glagaharjo', name: 'Barak Glagaharjo', lat: -7.6016399, lng: 110.4609847, capacity: 200, occupied: 15, region_id: '3404170', facilities: { toilet: true, dapur: true, ramah_disabilitas: false }, is_assembly_point: false, in_zone: true },
]
export type DemoCheckin = Checkin & { request_id: string; searchable: boolean }
export type OperationsState = {
  last_advance: number
  decision: 'draf' | 'disetujui' | 'ditolak'
  households: HouseholdRow[]
  shelters: Shelter[]
  checkins: DemoCheckin[]
  timeline: { at: string; percent: number }[]
  deliveries: { id: string; text: string; sent_at: string }[]
  roadBlocks: DemoRoadBlock[]
  meshReports: DemoMeshReport[]
  damage: DamageReport[]
  /** Zona kerja yang digambar operator (POST /api/ops/zones). */
  manualZones: HazardZone[]
}
/** `simulated` = bagian skenario latihan; hanya tampil saat mode simulasi aktif. */
export type DemoRoadBlock = RoadBlock & { simulated: boolean }
export type DemoMeshReport = MeshReport & { simulated: boolean }

// Jembatan di jalur Glagaharjo–Wukirsari (OSM). Jalur utama ke Wukirsari lewat sini; jalur alternatif tidak.
export const DEMO_BLOCK_POINT = { lat: -7.629585, lng: 110.455663 }

function seedMesh(): Pick<OperationsState, 'roadBlocks' | 'meshReports'> {
  // Waktu relatif terhadap saat latihan diaktifkan (state operasi dibuat ulang saat itu).
  const at = (minutesAgo: number) => new Date(Date.now() - minutesAgo * 60_000).toISOString()
  return {
    roadBlocks: [
      {
        id: 'rb-mesh-1', source: 'mesh', status: 'perlu_verifikasi', simulated: true,
        note: 'Laporan node node-a', created_at: at(4),
        geometry: segmentAt(DEMO_BLOCK_POINT.lat, DEMO_BLOCK_POINT.lng),
      },
    ],
    meshReports: [
      {
        id: 'mr-3', node_id: 'node-a', node_name: 'Glagaharjo', region_id: '3404170', code: 3, label: 'Jalan putus',
        people: null, lat: DEMO_BLOCK_POINT.lat, lng: DEMO_BLOCK_POINT.lng, raw: 'GTR|!node-a|3|0|-7.6296,110.4557',
        received_at: at(4), handled_at: null, road_block_id: 'rb-mesh-1', simulated: true,
      },
      {
        id: 'mr-2', node_id: 'node-b', node_name: 'Kepuharjo', region_id: '3404170', code: 2, label: 'Butuh jemput',
        people: 4, lat: -7.602714, lng: 110.449065, raw: 'GTR|!node-b|2|4|-7.6027,110.4491',
        received_at: at(9), handled_at: null, road_block_id: null, simulated: true,
      },
      {
        id: 'mr-1', node_id: 'node-a', node_name: 'Glagaharjo', region_id: '3404170', code: 1, label: 'Evakuasi selesai',
        people: 215, lat: -7.5838586, lng: 110.4577446, raw: 'GTR|!node-a|1|215|-7.5839,110.4577',
        received_at: at(2), handled_at: null, road_block_id: null, simulated: true,
      },
    ],
  }
}
export function initialOperations(): OperationsState {
  return { last_advance: Date.now(), decision: 'draf', households: seedHouseholds(), shelters: structuredClone(SHELTERS), checkins: [], timeline: [{ at: DEMO_TIME, percent: 0 }, { at: '2026-12-12T03:41:00Z', percent: 50 }, { at: '2026-12-12T04:20:00Z', percent: 62 }], deliveries: [], damage: [], manualZones: [], ...seedMesh() }
}
