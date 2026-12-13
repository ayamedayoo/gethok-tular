/**
 * DATA CONTOH kanal SMS/WA. Nomor selalu disamarkan; di mode mock tidak ada pesan yang benar-benar
 * dikirim. Daftar pelanggan disimpan di memori dan kembali ke awal saat halaman dimuat ulang.
 */
import type { DemoRegion, KanalStatus, Pelanggan } from '../../sains'
import type { User } from '../../types'
import { fail, hoursAgo, ok } from '../http'
import type { MockRoute } from '../router'

const ROLES = ['desa', 'bpbd', 'admin'] as const
const TOPIC_RE = /^([0-9]{7}|G:[A-Z]{3,4})$/

export const KANAL_REGIONS: DemoRegion[] = [
  { id: '3404060', name: 'NGEMPLAK', city_id: '3404' },
  { id: '3404070', name: 'CANGKRINGAN', city_id: '3404' },
  { id: '3404080', name: 'PAKEM', city_id: '3404' },
  { id: '3404090', name: 'TURI', city_id: '3404' },
  { id: '3310010', name: 'KEMALANG', city_id: '3310' },
  { id: '3309010', name: 'SELO', city_id: '3309' },
]

type Row = Pelanggan & { topic: string; active: boolean }

function seed(): Row[] {
  const tails = ['4821', '1193', '7350', '0062', '5518', '9024', '3307', '6645', '2289', '8170', '4402', '0915']
  const topics = ['3404070', '3404070', '3404070', '3404070', '3404070', '3404080', '3404080', '3404090', '3310010', 'G:MER', 'G:MER', '3404060']
  return tails.map((t, i) => ({
    id: `sub-${i + 1}`,
    nomor: `+62•••••${t}`,
    channel: i % 3 === 0 ? 'wa' : 'sms',
    sumber: i % 4 === 0 ? 'petugas' : 'sms',
    sejak: hoursAgo(24 * (i + 2)),
    terakhir_dikirim: i % 2 ? hoursAgo(5 + i) : null,
    topic: topics[i],
    active: true,
  }))
}

let rows: Row[] = seed()
let counter = rows.length

/** Untuk test: kembalikan daftar pelanggan contoh ke awal. */
export function resetKanal() {
  rows = seed()
  counter = rows.length
}

function inScope(user: User | null, topic: string) {
  if (!user || topic.startsWith('G:')) return true
  if (user.role === 'admin' || user.region_scope.includes('*')) return true
  return user.region_scope.some((s) => topic.startsWith(s))
}

function label(topic: string) {
  if (topic.startsWith('G:')) return `Gunung ${topic.slice(2)}`
  const r = KANAL_REGIONS.find((x) => x.id === topic)
  return r ? `Kec. ${r.name.charAt(0)}${r.name.slice(1).toLowerCase()}` : topic
}

function checkTopic(user: User | null, topic: string) {
  if (!TOPIC_RE.test(topic)) return fail(422, 'invalid', 'Topik harus kode kecamatan 7 digit atau G:<kode gunung>')
  if (!inScope(user, topic)) return fail(403, 'forbidden', 'Wilayah di luar cakupan akun Anda.')
  if (!topic.startsWith('G:') && !KANAL_REGIONS.some((r) => r.id === topic))
    return fail(404, 'not_found', 'Kecamatan tidak ditemukan')
  return null
}

function normalizePhone(raw: string) {
  const digits = raw.replace(/[\s\-().]/g, '')
  const m = /^(?:\+?62|0)(8\d{7,12})$/.exec(digits)
  return m ? `+62${m[1]}` : null
}

export const kanalRoutes: MockRoute[] = [
  {
    method: 'GET',
    path: '/api/public/regions/demo',
    handler: () => ok(KANAL_REGIONS, { disaster: false }),
  },
  {
    method: 'GET',
    path: '/api/ops/kanal/status',
    auth: [...ROLES],
    handler: ({ user }) => {
      const agg = new Map<string, { topic: string; label: string; sms: number; wa: number }>()
      for (const r of rows) {
        if (!r.active || !inScope(user, r.topic)) continue
        const a = agg.get(r.topic) ?? { topic: r.topic, label: label(r.topic), sms: 0, wa: 0 }
        a[r.channel]++
        agg.set(r.topic, a)
      }
      const data: KanalStatus = {
        sms_aktif: true,
        wa_aktif: false,
        nomor_uji_simulasi: 2,
        pelanggan: [...agg.values()].sort((a, b) => a.topic.localeCompare(b.topic)),
      }
      return ok(data, { disaster: false })
    },
  },
  {
    method: 'GET',
    path: '/api/ops/kanal/pelanggan',
    auth: [...ROLES],
    handler: ({ query, user }) => {
      const topic = query.get('topic') ?? ''
      const bad = checkTopic(user, topic)
      if (bad) return bad
      const list: Pelanggan[] = rows
        .filter((r) => r.active && r.topic === topic)
        .map(({ id, nomor, channel, sumber, sejak, terakhir_dikirim }) => ({ id, nomor, channel, sumber, sejak, terakhir_dikirim }))
        .reverse()
      return ok(list, { disaster: false })
    },
  },
  {
    method: 'POST',
    path: '/api/ops/kanal/pelanggan',
    auth: [...ROLES],
    handler: ({ body, user }) => {
      const b = (body ?? {}) as { phone?: string; channel?: 'sms' | 'wa'; topic?: string; consent?: boolean }
      if (b.consent !== true)
        return fail(422, 'consent', 'Warga harus setuju dahulu (persetujuan lisan dicatat petugas)')
      const bad = checkTopic(user, b.topic ?? '')
      if (bad) return bad
      const phone = normalizePhone(b.phone ?? '')
      if (!phone) return fail(422, 'invalid', 'Nomor HP Indonesia tidak sah (contoh 0812xxxxxxx)')
      const channel = b.channel === 'wa' ? 'wa' : 'sms'
      const nomor = `+62•••••${phone.slice(-4)}`
      const existing = rows.find((r) => r.topic === b.topic && r.channel === channel && r.nomor === nomor)
      if (existing) {
        existing.active = true
        existing.sumber = 'petugas'
        existing.sejak = new Date().toISOString()
      } else {
        counter++
        rows.push({
          id: `sub-${counter}`,
          nomor,
          channel,
          sumber: 'petugas',
          sejak: new Date().toISOString(),
          terakhir_dikirim: null,
          topic: b.topic!,
          active: true,
        })
      }
      const r = existing ?? rows[rows.length - 1]
      return { ...ok({ id: r.id, nomor, topic: r.topic, channel }, { disaster: false }), status: 201 }
    },
  },
  {
    method: 'DELETE',
    path: '/api/ops/kanal/pelanggan/:id',
    auth: [...ROLES],
    handler: ({ params, user }) => {
      const r = rows.find((x) => x.id === params.id)
      if (!r) return fail(404, 'not_found', 'tidak ditemukan')
      if (!inScope(user, r.topic)) return fail(403, 'forbidden', 'Wilayah di luar cakupan akun Anda.')
      r.active = false
      return ok({ id: r.id, active: false }, { disaster: false })
    },
  },
  {
    method: 'POST',
    path: '/api/ops/kanal/uji',
    auth: ['bpbd', 'admin'],
    handler: ({ query, body }) => {
      const channel = query.get('channel') ?? (body as { channel?: string } | null)?.channel ?? 'sms'
      if (channel === 'wa') return fail(503, 'unavailable', 'WhatsApp belum diatur')
      return ok({ ok: 2, gagal: 0 }, { disaster: false })
    },
  },
]
