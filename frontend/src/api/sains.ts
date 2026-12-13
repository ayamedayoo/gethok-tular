import type { FeatureCollection, Geometry } from 'geojson'
import { ApiError, getAccessToken } from './client'
import { API_BASE_URL, API_MODE } from './config'
import { responseErrorMessage } from './normalize'
import type { Attribution, Envelope } from './types'

/**
 * Tipe modul "Sains & estimasi" (backend/app/sains/*) dan kanal SMS/WA (backend/app/kanal).
 * Semua keluaran adalah ESTIMASI/heuristik; tidak ada yang menyatakan status/level gunung api.
 */

export type ExtraSource = {
  source: string
  license?: string
  license_url?: string
  url?: string
  fetched_at?: string | null
  used_for?: string
}

/** Atribusi modul sains: sumber MAGMA + label estimasi + sumber tambahan (mis. Open-Meteo). */
export type SainsAttribution = Attribution & {
  label?: string
  /** Teks atribusi Copernicus wajib (modul SAR). */
  copernicus?: string
  additional_sources?: ExtraSource[]
}

export type SainsEnvelope<T> = Omit<Envelope<T>, 'attribution'> & {
  attribution: SainsAttribution | null
}

// ---------- Abu (VONA + angin Open-Meteo) ----------
export type KelasAbu = 'tipis' | 'sedang' | 'tebal'

export type AbuKecamatan = {
  id: string
  nama: string
  kabupaten: string | null
  kelas: KelasAbu
  perkiraan_tiba_jam: number | null
  perkiraan_tiba_utc: string | null
  jarak_km: number
  arah_dari_gunung: string
}

export type AbuFootprintProps = {
  kelas: KelasAbu
  ambang_relatif: number
  keterangan: string
  tiba_paling_awal_jam: number | null
  label: string
}

export type AbuResult = {
  label: string
  vona: {
    noticenumber: string | null
    uuid: string | null
    gunung: string | null
    kode_gunung: string | null
    issued_utc: string | null
    vas: string | null
    deskripsi: string | null
    magma_url: string | null
  }
  kolom_abu: {
    puncak_m_dpl: number
    elevasi_kawah_m: number
    sumber: string
    catatan: string | null
  }
  waktu_mulai_utc: string
  waktu_akhir_utc: string
  jam: number
  angin: { sumber: string; lisensi: string; lapisan_hpa: number[]; diambil_pada: string | null }
  fraksi_massa_mengendap: number
  footprint: FeatureCollection<Geometry, AbuFootprintProps>
  kecamatan: AbuKecamatan[]
  catatan: string[]
  peringatan: string[]
}

// ---------- Guncangan gempa (IPE Allen, Wald & Worden 2012) ----------
export type GuncanganKecamatan = {
  region_id: string
  nama: string
  parent_id: string | null
  lat: number
  lng: number
  mmi: number
  mmi_romawi: string
  mmi_nilai: number
  mmi_sigma: number
  deskripsi: string
  jarak_episenter_km: number
  jarak_hiposenter_km: number
  di_luar_rentang_valid: boolean
}

export type GuncanganResult = {
  label: string
  mode: 'laporan_magma' | 'what_if'
  gempa: {
    id: string | null
    magnitudo: number
    kedalaman_km: number
    lat: number
    lng: number
    waktu: string | null
    zona_waktu: string | null
    lokasi: string | null
  }
  metode: { model: string; judul?: string; jurnal?: string; amplifikasi_mmi: number }
  catatan: string[]
  kecamatan: GuncanganKecamatan[]
  geojson: FeatureCollection
}

// ---------- Rantai bahaya (jaringan Bayes) ----------
export type RantaiPosterior = {
  label: string
  peluang: Record<string, number>
  hanya_level_resmi: Record<string, number>
}

export type RantaiResult = {
  label: string
  bukti: Record<string, string>
  posterior: Record<string, RantaiPosterior>
  titik_paling_mungkin_gagal: {
    simpul: string
    keadaan_gagal: string
    peluang: number
    peringkat: number
    label: string
  }[]
  cpt: Record<string, { parents: string[]; states: string[]; table: unknown; hanya_bukti?: boolean }>
  metode: string
  bukti_resmi: {
    volcano_code: string
    nama: string | null
    level: number | null
    status_text: string | null
    level_since: string | null
    sumber: string
  }
  okupansi_aplikasi: {
    kapasitas: number
    terisi: number
    okupansi_pct: number
    jumlah_pengungsian: number
  } | null
  okupansi_pct_dipakai: number | null
}

// ---------- Helicorder ----------
export type HeliSinyal = {
  mulai_menit: number
  selesai_menit: number
  durasi_detik: number
  baris: number
  amplitudo_maks_px: number
  amplitudo_relatif: number
  kelas_durasi_heuristik: 'pendek' | 'panjang'
}

export type HeliResult = {
  label: string
  jumlah_sinyal: number
  per_jam: { jam_ke: number; jumlah: number }[]
  sinyal: HeliSinyal[]
  meta: {
    jumlah_baris: number
    durasi_gambar_menit: number
    detik_per_px?: number
    [key: string]: unknown
  }
  catatan: string[]
  sumber?: {
    volcano?: string
    scnl?: string
    url_gambar?: string | null
    waktu_sumber?: string | null
    unggahan?: boolean
    nama_berkas?: string
    dianalisis_pada?: string
  }
}

// ---------- Lahar (hujan Open-Meteo + sungai OSM) ----------
export type LaharLevel = 'pantau' | 'waspadai_lahar' | 'jauhi_sungai'

export type LaharRiverProps = {
  id: string | number
  name: string
  kind: string
  upstream_distance_km?: number
  level: LaharLevel
  level_label: string
  advice: string
  max_intensity_mm_per_h: number
  accumulated_mm: number
  max_2h_mm: number
  peak_at: string | null
  window: { start: string; end: string } | null
  reasons: string[]
  districts: { id: string; name: string; parent_id: string | null; distance_km: number }[]
}

export type LaharResult = {
  label: string
  volcano: { code: string; name: string | null; lat: number; lng: number }
  hours: number
  levels: { level: LaharLevel; label: string; advice: string }[]
  summary: Record<LaharLevel, number>
  thresholds: { hourly_mm: number; two_hour_mm: number; accumulated_mm: number; source: string; note: string }
  rivers: FeatureCollection<Geometry, LaharRiverProps>
  districts: { id: string; name: string; parent_id: string | null; level: LaharLevel; level_label: string; rivers: string[] }[]
  status_note: string
  attribution: string
}

// ---------- SAR Sentinel-1 (deteksi perubahan permukaan) ----------
export type SarProps = {
  id: number | string
  luas_km2: number
  arah: 'naik' | 'turun'
  rerata_perubahan_db: number
  titik_wakil?: [number, number]
}

export type SarResult = {
  id: string
  label: string
  sintetis?: boolean
  gunung: { kode: string; nama: string | null; lat: number | null; lng: number | null }
  tanggal_kejadian: string
  dibuat_pada: string
  sumber_data: {
    arah_orbit?: string
    orbit_relatif?: number
    adegan_sebelum?: { id?: string; datetime?: string }[]
    adegan_sesudah?: { id?: string; datetime?: string }[]
    tahun_data?: number[]
  }
  total_luas_berubah_km2: number
  perubahan: FeatureCollection<Geometry, SarProps>
  ringkasan_kecamatan: {
    id: string
    nama: string
    kabupaten: string | null
    luas_berubah_km2: number
    jarak_titik_ke_perubahan_km: number
  }[]
  luas_di_luar_kecamatan_terdaftar_km2: number
  catatan: string[]
}

// ---------- Kanal SMS/WA ----------
export type KanalStat = { topic: string; label: string; sms: number; wa: number }

export type KanalStatus = {
  sms_aktif: boolean
  wa_aktif: boolean
  nomor_uji_simulasi: number
  pelanggan: KanalStat[]
}

export type Pelanggan = {
  id: string
  nomor: string
  channel: 'sms' | 'wa'
  sumber: string
  sejak: string | null
  terakhir_dikirim: string | null
}

export type DemoRegion = {
  id: string
  name: string
  city_id?: string | null
}

export const HELI_MAX_BYTES = 5 * 1024 * 1024
export const HELI_TYPES = ['image/png', 'image/jpeg', 'image/gif']

/**
 * Unggah gambar helicorder (multipart). Klien `api` hanya mengirim JSON, jadi unggahan
 * memakai fetch + FormData langsung; di mode mock diteruskan ke router tiruan.
 */
export async function analyzeHelicorder(
  file: File,
  menitPerBaris: number,
): Promise<SainsEnvelope<HeliResult>> {
  const token = getAccessToken()
  if (API_MODE === 'mock') {
    const { handleMock } = await import('./mock')
    const res = await handleMock(
      'POST',
      '/api/ops/sains/helicorder/analyze',
      { nama_berkas: file.name, ukuran: file.size, menit_per_baris: menitPerBaris },
      token,
    )
    if (res.status >= 400)
      throw new ApiError(res.status, 'mock', responseErrorMessage(res.body, res.status))
    return res.body as SainsEnvelope<HeliResult>
  }
  const form = new FormData()
  form.append('image', file)
  form.append('menit_per_baris', String(menitPerBaris))
  let res: Response
  try {
    res = await fetch(`${API_BASE_URL}/api/ops/sains/helicorder/analyze`, {
      method: 'POST',
      body: form,
      credentials: 'include',
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    })
  } catch {
    throw new ApiError(0, 'network', 'Tidak bisa menghubungi server Gethok Tular. Periksa koneksi internet.')
  }
  const isJson = res.headers.get('content-type')?.includes('application/json')
  const payload: unknown = isJson ? await res.json() : await res.text()
  if (!res.ok) {
    const code = (payload as { error?: { code?: string } })?.error?.code ?? 'unknown'
    throw new ApiError(res.status, code, responseErrorMessage(payload, res.status))
  }
  return payload as SainsEnvelope<HeliResult>
}
