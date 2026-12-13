import { isLevel } from '../lib/levels'

type RecordValue = Record<string, unknown>
const obj = (value: unknown): RecordValue =>
  value && typeof value === 'object' && !Array.isArray(value)
    ? (value as RecordValue)
    : {}
const text = (value: unknown, fallback = '') =>
  typeof value === 'string' ? value : fallback

/** Koordinat kejadian dari meta backend (gempa: lat/lng MAGMA), hanya bila keduanya angka di sekitar Indonesia. */
function alertLocation(row: Record<string, unknown>) {
  if (row.location) return row.location
  const meta = obj(row.meta)
  const lat = Number(meta.lat)
  const lng = Number(meta.lng)
  if (meta.lat == null || meta.lng == null || !Number.isFinite(lat) || !Number.isFinite(lng)) return undefined
  if (lat < -15 || lat > 10 || lng < 90 || lng > 145) return undefined
  return { lat, lng, label: typeof meta.place === 'string' ? meta.place : undefined }
}
function alert(value: unknown) {
  const row = obj(value)
  return {
    ...row,
    excerpt: row.excerpt ?? row.text_verbatim ?? '',
    targets: row.targets ?? [],
    location: alertLocation(row),
  }
}
function volcano(value: unknown) {
  const row = obj(value)
  return {
    ...row,
    level: isLevel(Number(row.level)) ? Number(row.level) : 0,
    level_text: row.level_text ?? row.status_text ?? 'Status belum tersedia',
    status_since: row.status_since ?? row.level_since ?? '',
  }
}
function varReport(value: unknown) {
  if (!value) return null
  const row = obj(value)
  if ('recommendation' in row) return row
  const report = obj(row.laporan_terakhir),
    visual = obj(report.visual),
    seismic = obj(report.gempa)
  return {
    noticenumber: report.noticenumber ?? '',
    issued_at: report.tanggal ?? '',
    period: null,
    visual: visual.deskripsi ?? null,
    seismic: Array.isArray(seismic.deskripsi)
      ? seismic.deskripsi.join('\n')
      : (seismic.deskripsi ?? null),
    recommendation: report.rekomendasi ?? '',
    url: obj(row.share).url ?? row.url ?? '',
  }
}
function detail(value: unknown) {
  const row = obj(value),
    ven = obj(row.ven_latest),
    vona = obj(row.vona_latest)
  return {
    ...volcano(row),
    var_latest: varReport(row.var_latest),
    ven_latest: row.ven_latest
      ? 'text' in ven
        ? ven
        : {
            id: ven.id,
            issued_at: ven.iso_datetime ?? '',
            text: obj(ven.deskripsi).visual ?? '',
            url: obj(ven.share).url ?? '',
          }
      : null,
    vona_latest: row.vona_latest
      ? 'text' in vona
        ? vona
        : {
            uuid: vona.uuid,
            issued_at: vona.issued_utc ?? '',
            color_code: vona.cu_code ?? '',
            ash_direction: null,
            text: vona.description ?? '',
            url: obj(vona.share).url ?? '',
          }
      : null,
    official_zone: row.official_zone ?? null,
    official_zone_geometry: row.official_zone_geometry ?? null,
    zone_mismatch: row.zone_mismatch ?? null,
  }
}

/** Menyesuaikan format backend yang tersedia tanpa mengubah teks sumber. */
export function normalizeResponse(url: string, payload: unknown): unknown {
  const path = url.split('?')[0]
  const body = obj(payload)
  if (path === '/api/public/health')
    return {
      ...body,
      server_time: body.server_time ?? body.time,
      simulation: body.simulation ?? false,
    }
  if (path === '/api/ops/me') {
    const user = 'data' in body ? obj(body.data) : body
    return { ...user, display_name: user.display_name ?? user.username }
  }
  if (!('data' in body)) return payload
  const data = obj(body.data)
  let adapted: unknown = body.data
  if (path === '/api/public/volcanoes' || path === '/api/public/sim/volcanoes')
    adapted = Array.isArray(body.data) ? body.data.map(volcano) : []
  else if (/^\/api\/public\/(sim\/)?volcanoes\/[^/]+$/.test(path))
    adapted = detail(data)
  else if (path === '/api/public/location-check')
    adapted = {
      ...data,
      point: data.point ?? data.rounded,
      alerts: data.alerts ?? data.related_alerts ?? [],
      district: data.district ?? null,
    }
  else if (/\/regions\//.test(path) && Array.isArray(body.data)) {
    const level = path.endsWith('/provinces')
      ? 'province'
      : path.endsWith('/cities')
        ? 'city'
        : 'district'
    adapted = body.data.map((value) => ({
      ...obj(value),
      level: obj(value).level ?? level,
    }))
  } else if (path === '/api/public/alerts' || path === '/api/public/sim/alerts')
    adapted = Array.isArray(body.data) ? body.data.map(alert) : []
  else if (/^\/api\/public\/(sim\/)?alerts\/[^/]+$/.test(path)) adapted = alert(data)
  else if (path === '/api/ops/recovery/needs' && Array.isArray(data.shelters))
    adapted = data.shelters.map((value) => {
      const row = obj(value)
      const rawItems = Array.isArray(row.items) ? row.items.map(obj) : []
      return { ...row, name: row.shelter,
        water_l: rawItems.find((item) => item.key === 'air_minum')?.jumlah ?? 0,
        masks: rawItems.find((item) => item.key === 'masker')?.jumlah ?? 0,
        items: rawItems.map((value) => {
        const item = obj(value)
        return { ...item, label: item.nama, quantity: item.jumlah, unit: item.satuan }
      }) }
    })
  else if (path.startsWith('/api/public/subscribe/')) {
    const id = path.split('/').pop() ?? ''
    adapted = {
      ...data,
      region: data.region ?? { id, name: 'Wilayah ' + id, level: 'district' },
    }
  } else if (path === '/api/ops/simulation' && data.state)
    adapted = { ...obj(data.state), scenarios: data.scenarios }
  else if (
    path === '/api/ops/dashboard/summary' &&
    'refugees_registered' in data
  )
    adapted = {
      ...data,
      evacuees: data.refugees_registered,
      volcanoes_elevated: Array.isArray(data.volcanoes_level_ge_2)
        ? data.volcanoes_level_ge_2.length
        : 0,
      mesh_nodes_total: data.mesh_nodes_total ?? null,
      system: obj(data.system).status ?? 'degraded',
      quota: data.quota ?? null,
    }
  else if (path === '/api/public/verify') {
    const results: Record<string, string> = {
      asli: 'match',
      berubah: 'changed',
      tidak_ditemukan: 'missing',
      ambigu: 'ambiguous',
    }
    adapted = {
      ...data,
      result: results[text(data.result)] ?? data.result,
      expected: data.expected ?? data.original ?? null,
    }
  }
  return { ...body, data: adapted }
}

export function responseErrorMessage(payload: unknown, status: number): string {
  const body = obj(payload)
  const message = obj(body.error).message
  if (typeof message === 'string') return message
  if (typeof body.detail === 'string') return body.detail
  if (Array.isArray(body.detail))
    return body.detail
      .map((item) => text(obj(item).msg))
      .filter(Boolean)
      .join('. ')
  if (status === 404)
    return 'Layanan ini belum tersedia di server. Coba lagi setelah integrasi selesai.'
  if (status === 401) return 'Sesi sudah berakhir. Silakan masuk kembali.'
  return 'Permintaan gagal (' + status + '). Silakan coba lagi.'
}
