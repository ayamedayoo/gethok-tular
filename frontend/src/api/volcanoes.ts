import { isLevel } from '../lib/levels'
import type { VarReport, VenReport, VolcanoDetail, VolcanoSummary, VonaReport } from './types'

export type VolcanoResponse = Omit<VolcanoSummary, 'level' | 'level_text' | 'status_since'> & {
  level: number | null
  level_text?: string | null
  status_text?: string | null
  status_since?: string | null
  level_since?: string | null
}

type SharedReport = { share?: { url?: string | null } | null }

type RawVar = SharedReport & {
  laporan_terakhir: {
    noticenumber: string
    tanggal: string
    visual?: { deskripsi?: string }
    gempa?: { deskripsi?: string[] }
    rekomendasi: string
  }
}

type RawVen = SharedReport & { id: string; iso_datetime: string; deskripsi?: { visual?: string } }
type RawVona = SharedReport & { uuid: string; issued_utc: string; cu_code: string; description: string }

export type VolcanoDetailResponse = VolcanoResponse & Pick<VolcanoDetail, 'magma_url'> &
  Partial<Pick<VolcanoDetail, 'official_zone' | 'official_zone_geometry' | 'zone_mismatch'>> & {
    var_latest: VarReport | RawVar | null
    ven_latest: VenReport | RawVen | null
    vona_latest: VonaReport | RawVona | null
  }

function validDate(value: string | null | undefined) {
  return value && Number.isFinite(Date.parse(value)) ? value : null
}

export function volcanoSummary(volcano: VolcanoResponse): VolcanoSummary {
  return {
    code: volcano.code,
    name: volcano.name,
    province: volcano.province,
    lat: volcano.lat,
    lng: volcano.lng,
    level: volcano.level !== null && isLevel(volcano.level) ? volcano.level : null,
    level_text: volcano.level_text ?? volcano.status_text ?? 'Status belum tersedia',
    status_since: validDate(volcano.status_since ?? volcano.level_since),
  }
}

export function volcanoDetail(volcano: VolcanoDetailResponse): VolcanoDetail {
  const activity = volcano.var_latest
  const eruption = volcano.ven_latest
  const aviation = volcano.vona_latest
  const varReport = activity && 'laporan_terakhir' in activity ? activity.laporan_terakhir : null
  const venDate = eruption && 'iso_datetime' in eruption ? validDate(eruption.iso_datetime) : null
  const vonaDate = aviation && 'issued_utc' in aviation ? validDate(aviation.issued_utc) : null

  return {
    ...volcanoSummary(volcano),
    magma_url: volcano.magma_url,
    official_zone: volcano.official_zone ?? null,
    official_zone_geometry: volcano.official_zone_geometry ?? null,
    zone_mismatch: volcano.zone_mismatch ?? null,
    var_latest: activity && 'laporan_terakhir' in activity && varReport
      ? {
          noticenumber: varReport.noticenumber,
          issued_at: validDate(varReport.tanggal),
          period: null,
          visual: varReport.visual?.deskripsi ?? null,
          seismic: varReport.gempa?.deskripsi?.join('\n') || null,
          recommendation: varReport.rekomendasi,
          url: activity.share?.url ?? volcano.magma_url,
        }
      : activity && 'issued_at' in activity ? activity : null,
    ven_latest: eruption && 'iso_datetime' in eruption
      ? venDate && eruption.deskripsi?.visual
        ? { id: eruption.id, issued_at: venDate, text: eruption.deskripsi.visual, url: eruption.share?.url ?? volcano.magma_url }
        : null
      : eruption,
    vona_latest: aviation && 'issued_utc' in aviation
      ? vonaDate
        ? {
            uuid: aviation.uuid,
            issued_at: vonaDate,
            color_code: aviation.cu_code,
            ash_direction: null,
            text: aviation.description,
            url: aviation.share?.url ?? volcano.magma_url,
          }
        : null
      : aviation,
  }
}
