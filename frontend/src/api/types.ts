/**
 * Kontrak data antara frontend dan backend Gethok Tular (PRD Bagian 11).
 * Backend mengisi tipe ini dari API MAGMA; frontend tidak pernah memanggil MAGMA langsung.
 * Teks yang ditandai "verbatim" wajib sama persis dengan sumber.
 */
import type { LineString, MultiPolygon, Point, Polygon } from 'geojson'

export type Attribution = {
  /** Selalu "MAGMA Indonesia, PVMBG" untuk data bencana. */
  source: string
  /** Data latihan dari demo browser. */
  example?: boolean
  /** Kapan backend kita mengambil data dari MAGMA (ISO UTC). */
  fetched_at: string
  /** Kapan sumber menerbitkan atau memperbarui data, kalau tersedia (ISO UTC). */
  source_updated_at: string | null
  /** true kalau umur cache melewati 2x interval polling (PRD R12). */
  stale: boolean
  disclaimer: string
}

export type Envelope<T> = {
  data: T
  attribution: Attribution | null
  simulated: boolean
}

export type ApiErrorBody = { error: { code: string; message: string } }

// ---------- Umum ----------

export type Health = {
  status: 'ok' | 'degraded' | 'stale'
  simulation: boolean
  server_time: string
}

export type Region = {
  id: string
  name: string
  level: 'province' | 'city' | 'district'
}

// ---------- Gunung api (F02) ----------

export type VolcanoLevel = 1 | 2 | 3 | 4

export type VolcanoSummary = {
  code: string
  name: string
  /** Angka level dari API. Hanya untuk warna; teks yang tampil tetap level_text. */
  /** 0 menandai data status belum tersedia, bukan tingkat aktivitas resmi. */
  level: VolcanoLevel | 0
  /** Verbatim dari volcano/list/status-date, mis. "Level II (Waspada)". */
  level_text: string
  /** Tanggal status berlaku (ISO). */
  status_since: string
  lat: number
  lng: number
  province: string | null
}

export type VarReport = {
  noticenumber: string
  issued_at: string
  period: string | null
  /** Verbatim. */
  visual: string | null
  /** Verbatim. */
  seismic: string | null
  /** Verbatim. */
  recommendation: string
  url: string
}

export type VenReport = {
  id: string
  issued_at: string
  /** Verbatim. */
  text: string
  url: string
}

export type VonaReport = {
  uuid: string
  issued_at: string
  /** Kode warna penerbangan verbatim (GREEN/YELLOW/ORANGE/RED). */
  color_code: string
  /** Arah sebaran abu verbatim, kalau ada. */
  ash_direction: string | null
  /** Verbatim. */
  text: string
  url: string
}

/** Properti poligon Zona Rekomendasi resmi (layer pmbgi:ga_rek), verbatim. */
export type OfficialZoneProps = {
  NAMOBJ: string
  REKOM: string
  RADUM: number | null
  TIM: string
  THNREK: number | null
  STSAPI: number | null
}

export type VolcanoDetail = VolcanoSummary & {
  var_latest: VarReport | null
  ven_latest: VenReport | null
  vona_latest: VonaReport | null
  official_zone: OfficialZoneProps | null
  /** Poligon zona resmi dari GetFeatureInfo `ga_rek` (cache backend 24 jam), untuk digambar di peta. */
  official_zone_geometry: Polygon | MultiPolygon | null
  /** Peringatan F06 bila radius VAR terbaru berbeda dengan zona resmi. */
  zone_mismatch: { var_radius_km: number; zone_radius_km: number } | null
  magma_url: string
}

// ---------- Cek lokasi (F03) ----------

/** Isi my-location dari MAGMA, diteruskan apa adanya (kunci asli dipertahankan). */
export type HazardAtPoint = {
  provinsi: string | null
  kab_kota: string | null
  volcano: { namobj: string; remark: string; indga: number | null } | null
  volcano_advisory: string | null
  ground_movement: { unsur: string; wilayah: string } | null
  earthquake: { kelas: string; namobj: string } | null
  tsunami: { kelas: string; namobj: string } | null
}

export type LocationCheck = {
  /** Titik setelah dibulatkan 3 desimal oleh backend. */
  point: { lat: number; lng: number }
  hazard: HazardAtPoint
  district: Region | null
  alerts: AlertSummary[]
}

// ---------- Kabar (F04, F05) ----------

export type AlertType = 'VAR' | 'VEN' | 'VONA' | 'EQ' | 'GM' | 'LAPSUS'

export type AlertSummary = {
  location?: { lat: number; lng: number; label?: string }
  id: string
  source_type: AlertType
  title: string
  volcano_code: string | null
  source_issued_at: string
  /** Potongan verbatim untuk daftar. */
  excerpt: string
  /** Kode pendek untuk Cek Keaslian (F15). */
  short_code: string
  simulated: boolean
}

export type AlertDetail = AlertSummary & {
  /** Verbatim lengkap. */
  text_verbatim: string
  source_url: string
  detected_at: string
  targets: Region[]
}

export type Subscription = {
  region: Region
  topic: string
  ntfy_url: string
  web_url: string
}

// ---------- Zona (F06) ----------

export type ZoneKind = 'official_rek' | 'radius' | 'sector' | 'manual'
export type ZoneStatus = 'draf' | 'disetujui' | 'ditolak' | 'kedaluwarsa'

export type HazardZone = {
  id: string
  volcano_code: string
  kind: ZoneKind
  status: ZoneStatus
  /** Label wajib, mis. "Zona Rekomendasi PVMBG per 16 Jan 2024". */
  label: string
  official_props: OfficialZoneProps | null
  /** Kalimat VAR verbatim yang menjadi dasar zona kerja. */
  source_sentence: string | null
  source_issued_at: string | null
  radius_km: number | null
  geometry: Polygon | MultiPolygon
  created_at: string
  approved_at: string | null
  simulated: boolean
}

// ---------- Pengungsian dan rute (F07, F08) ----------

export type Shelter = {
  id: string
  name: string
  region_id: string
  lat: number
  lng: number
  capacity: number
  occupied: number
  facilities: { toilet: boolean; dapur: boolean; ramah_disabilitas: boolean }
  is_assembly_point: boolean
  /** true kalau titiknya di dalam zona aktif (harus dikosongkan). */
  in_zone: boolean
}

export type TravelMode = 'foot' | 'motor' | 'car'

export type RouteResult = {
  geometry: LineString
  distance_m: number
  duration_s: number
  mode: TravelMode
  origin_in_zone: boolean
  destination: { shelter_id: string; name: string }
  instructions: { text: string; distance_m: number }[]
  note: string
}

/** Jalan putus (PRD F07/F14). Hanya status `disetujui` yang dihindari rute. */
export type RoadBlockStatus = 'perlu_verifikasi' | 'disetujui' | 'ditolak' | 'dibuka'
export type RoadBlock = {
  id: string
  /** `operator` = ditandai petugas; `mesh` = laporan node kentongan kode 3. */
  source: 'operator' | 'mesh' | string
  status: RoadBlockStatus
  note: string | null
  geometry: LineString | null
  created_at: string
}

/** Laporan balik dari node kentongan: 1 evakuasi selesai, 2 butuh jemput, 3 jalan putus. */
export type MeshReport = {
  id: string
  node_id: string
  node_name: string
  region_id: string | null
  code: 1 | 2 | 3
  label: string
  people: number | null
  lat: number | null
  lng: number | null
  raw: string
  received_at: string
  handled_at: string | null
  road_block_id: string | null
}

export type Checkin = {
  id: string
  household_code: string | null
  head_name: string
  shelter_id: string
  people: number
  composition: {
    balita: number
    lansia: number
    disabilitas: number
    ibu_hamil: number
  }
  checked_in_at: string
  checked_out_at: string | null
}

export type Vehicle = {
  id: string
  name: string
  seats: number
  wheelchair: boolean
  status: string
  lat: number | null
  lng: number | null
}

export type LogisticsItem = {
  key: string
  nama: string
  jumlah: number
  satuan: string
  dasar: string
  alasan: string | null
}
export type LogisticsNeeds = {
  label: string
  days: number
  shelters: {
    shelter_id: string
    shelter: string
    people: number
    composition: Record<string, number>
    vona_active: boolean
    items: LogisticsItem[]
  }[]
}

// ---------- Absen Evakuasi (F27) ----------

export type HouseholdStatus = 'belum' | 'aman' | 'mandiri' | 'perlu_pindah'

export type EvacEpisode = {
  id: string
  volcano_code: string
  volcano_name: string
  zone_label: string
  previous_zone_label: string | null
  /** Verbatim dari laporan sumber. */
  recommendation_text: string
  source_issued_at: string
  started_at: string
  simulated: boolean
}

export type DusunProgress = {
  name: string
  desa: string
  households: number
  people: number
  safe: number
  self_evacuated: number
  must_move: number
  vulnerable_waiting: number
  is_new: boolean
  done_at: string | null
  lat: number
  lng: number
}

export type EvacProgress = {
  episode: EvacEpisode
  totals: {
    dusun: number
    households: number
    people: number
    safe_households: number
    new_households: number
    vulnerable: number
    vulnerable_picked: number
  }
  dusun: DusunProgress[]
  shelters_in_zone: {
    id: string
    name: string
    occupants: number
    emptied_at: string | null
  }[]
  /** Titik waktu progres (untuk grafik), persen KK aman. */
  timeline: { at: string; percent: number }[]
}

export type HouseholdRow = {
  id: string
  code: string
  head_name: string
  dusun: string
  members: number
  status: HouseholdStatus
  shelter_name: string | null
  vulnerable: {
    name: string
    category: string
    priority: number
    picked_up_at: string | null
  }[]
}

// ---------- Operator ----------

export type Role = 'admin' | 'bpbd' | 'desa' | 'posko' | 'pengamat'

export type User = {
  id: string
  username: string
  display_name: string
  role: Role
  region_scope: string[]
}

export type LoginResult = { access_token: string; user: User }

export type DashboardSummary = {
  volcanoes_elevated: number
  alerts_24h: number
  evacuees: number
  vulnerable_waiting: number
  mesh_nodes_online: number
  mesh_nodes_total: number | null
  system: 'ok' | 'degraded' | 'stale'
  quota: { used: number; limit: number } | null
}

export type GeoPoint = Point

/** Gladi Digital (F22): simulasi evakuasi berbasis agen untuk perencanaan. */
export type GladiCalibration = {
  /** `bawaan` = asumsi 5 menit; `data_checkin` = median dari check-in Absen Evakuasi (F25). */
  source: 'bawaan' | 'data_checkin'
  n: number
  reaction_median_s: number
  note: string
  episode_id?: string
  episode_started_at?: string
}
export type GladiSegment = {
  name: string
  highway: string | null
  length_m: number
  peak_people: number
  peak_load_pct: number
  geometry: LineString
}
export type GladiShelter = {
  shelter_id: string
  name: string
  capacity: number
  occupied_now: number
  arrivals: number
  total_after: number
  over_capacity: boolean
  excess: number
}
export type GladiResult = {
  label: string
  simulated: boolean
  volcano_code: string
  mode: 'foot' | 'car'
  created_at: string
  zones: { id: string; label: string }[]
  households: number
  people: number
  unreachable_people: number
  not_arrived_people: number
  evacuation_minutes: { p50: number | null; p90: number | null; p100: number | null }
  busiest_segments: GladiSegment[]
  shelters: GladiShelter[]
  over_capacity: GladiShelter[]
  parameters: { reaction_median_s: number; seed: number; graph_nodes?: number; graph_edges?: number }
  calibration: GladiCalibration
  attribution: string
}

/** Laporan kerusakan (F24). Saran kategori OpenCLIP hanya draf; petugas yang memutuskan. */
export type DamageCategory = 'ringan' | 'sedang' | 'berat'
export type DamageReport = {
  id: string
  lat: number
  lng: number
  region_id: string | null
  suggested_category: DamageCategory | null
  suggestion: Partial<Record<DamageCategory, number>> | null
  suggestion_label: string
  verified_category: DamageCategory | null
  verified_at: string | null
  status: 'draf' | 'terverifikasi'
  note: string | null
  created_at: string
  photo_url: string
  simulated: boolean
}

/** Ringkasan jeda dalam detik (PR dampak). Kosong bila belum ada data. */
export type LagSummary = { n: number; median_s: number | null; p90_s: number | null; max_s: number | null }

/** `GET /api/public/impact`: angka agregat tanpa data pribadi. */
export type ImpactMetrics = {
  delivery_failures?: Record<string, number>
  window_days: number
  simulated: boolean
  alerts: { total: number; by_type: Record<string, number> }
  detect_lag: LagSummary
  send_lag_by_channel: Record<string, LagSummary>
  end_to_end: LagSummary
  kentongan_ack: { sent: number; acked: number; rate: number | null; lag: LagSummary }
  magma_endpoints: { registered: number; called: number; calls: Record<string, number>; not_called: string[] }
  definitions: Record<string, string>
  computed_at: string
  since: string
}

/** `GET /api/public/edukasi`: materi belajar, bukan peringatan. */
export type EdukasiContent = {
  label: string
  tingkat_aktivitas: { level: number; status: string; arti: string; yang_dilakukan: string[] }[]
  rujukan_status: string
  tas_siaga: { item: string; wajib: boolean }[]
  kuis: { tanya: string; pilihan: string[]; jawaban: number; penjelasan: string }[]
  latihan_rute: { endpoint: string; radius_km: { min: number; max: number; default: number }; keterangan: string }
}

/** `GET /api/public/edukasi/latihan-rute`: rute keluar dari zona fiktif, selalu berlabel LATIHAN. */
export type LatihanRoute = Omit<RouteResult, 'note' | 'origin_in_zone'> & {
  latihan: {
    label: string
    volcano: { code: string; name: string }
    radius_km: number
    zone: Polygon
    status_resmi_saat_ini: string | null
  }
}
