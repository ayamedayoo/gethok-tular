const TZ = 'Asia/Jakarta'

const tanggal = new Intl.DateTimeFormat('id-ID', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  timeZone: TZ,
})
const tanggalPendek = new Intl.DateTimeFormat('id-ID', {
  day: 'numeric',
  month: 'short',
  timeZone: TZ,
})
const hari = new Intl.DateTimeFormat('id-ID', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  year: 'numeric',
  timeZone: TZ,
})
const jam = new Intl.DateTimeFormat('id-ID', {
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
  timeZone: TZ,
})

function toDate(iso: string) {
  return new Date(iso)
}

/** "19.40 WIB" */
export function formatJam(iso: string) {
  return iso && !Number.isNaN(Date.parse(iso))
    ? `${jam.format(toDate(iso)).replace(':', '.')} WIB`
    : 'Belum tersedia'
}

/** "12 Des 2026" */
export function formatTanggal(iso: string) {
  return iso && !Number.isNaN(Date.parse(iso))
    ? tanggal.format(toDate(iso))
    : 'Belum tersedia'
}

/** "Sabtu, 12 Desember 2026" */
export function formatHari(d: Date = new Date()) {
  return hari.format(d)
}

/** "12 Des 2026, 19.40 WIB" */
export function formatWaktu(iso: string) {
  return /^\d{4}-\d{2}-\d{2}$/.test(iso)
    ? formatTanggal(iso)
    : `${formatTanggal(iso)}, ${formatJam(iso)}`
}

/** "Hari ini 19.40 WIB", "Kemarin 07.15 WIB", atau "9 Des, 07.15 WIB". */
export function formatWaktuSingkat(iso: string, now: Date = new Date()) {
  const d = toDate(iso)
  const key = (x: Date) => tanggal.format(x)
  if (key(d) === key(now)) return `Hari ini ${formatJam(iso)}`
  const kemarin = new Date(now.getTime() - 86_400_000)
  if (key(d) === key(kemarin)) return `Kemarin ${formatJam(iso)}`
  return `${tanggalPendek.format(d)}, ${formatJam(iso)}`
}

/** "baru saja", "8 menit lalu", "3 jam lalu", lalu tanggal. */
export function formatRelatif(iso: string, now: number = Date.now()) {
  const menit = Math.round((now - toDate(iso).getTime()) / 60_000)
  if (menit < 1) return 'baru saja'
  if (menit < 60) return `${menit} menit lalu`
  const jamLalu = Math.round(menit / 60)
  if (jamLalu < 24) return `${jamLalu} jam lalu`
  return formatTanggal(iso)
}

/** "2 jam 15 menit" dari jumlah detik. */
export function formatDurasi(detik: number) {
  const total = Math.max(0, Math.round(detik / 60))
  const j = Math.floor(total / 60)
  const m = total % 60
  if (j === 0) return `${m} menit`
  return m === 0 ? `${j} jam` : `${j} jam ${m} menit`
}

/** Tanggal penetapan zona dari properti TIM, mis. "2024-01-16Z" menjadi "16 Jan 2024". */
export function formatTanggalZona(tim: string) {
  return /^\d{4}-\d{2}-\d{2}/.test(tim)
    ? formatTanggal(`${tim.slice(0, 10)}T00:00:00Z`)
    : tim
}
