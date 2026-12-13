/**
 * Aksesibilitas kabar (ide 24): untuk warga tuli/kurang dengar dan netra/kurang lihat.
 * - Getar dengan pola berbeda: kabar letusan/VONA/laporan khusus vs laporan rutin.
 * - Kedip layar (untuk warga tuli) dan kontras tinggi + huruf besar.
 * - Bacakan kabar dengan suara HP (speechSynthesis; bekerja tanpa internet bila suara bahasa Indonesia terpasang).
 * Pengaturan disimpan di HP saja (localStorage), tidak dikirim ke server.
 */
export type AksesSetting = {
  getar: boolean
  kedip: boolean
  bacakan: boolean
  kontras: boolean
  hurufBesar: boolean
}

const KEY = 'gt-akses'
export const DEFAULT_AKSES: AksesSetting = {
  getar: true,
  kedip: false,
  bacakan: false,
  kontras: false,
  hurufBesar: false,
}

/** Pola getar (ms). Panjang-panjang-panjang = kabar penting; pendek-pendek = laporan rutin. */
export const POLA_GETAR = {
  penting: [700, 250, 700, 250, 700],
  rutin: [200, 150, 200],
} as const

const PENTING = new Set(['VEN', 'VONA', 'LAPSUS'])

export function readAkses(): AksesSetting {
  try {
    return { ...DEFAULT_AKSES, ...(JSON.parse(localStorage.getItem(KEY) ?? '{}') as Partial<AksesSetting>) }
  } catch {
    return DEFAULT_AKSES
  }
}

export function saveAkses(s: AksesSetting) {
  localStorage.setItem(KEY, JSON.stringify(s))
  applyAkses(s)
}

export function applyAkses(s: AksesSetting = readAkses()) {
  const root = document.documentElement
  root.classList.toggle('akses-kontras', s.kontras)
  root.classList.toggle('akses-huruf-besar', s.hurufBesar)
}

export type KabarRingkas = { source_type?: string; headline?: string; text_verbatim?: string; simulated?: boolean }

export function polaUntuk(kabar: KabarRingkas) {
  return PENTING.has(kabar.source_type ?? '') ? POLA_GETAR.penting : POLA_GETAR.rutin
}

function kedip() {
  const el = document.createElement('div')
  el.className = 'akses-kedip'
  el.setAttribute('aria-hidden', 'true')
  document.body.appendChild(el)
  window.setTimeout(() => el.remove(), 3200)
}

function bacakan(text: string) {
  if (!('speechSynthesis' in window)) return
  const u = new SpeechSynthesisUtterance(text)
  u.lang = 'id-ID'
  u.rate = 0.9
  const id = window.speechSynthesis.getVoices().find((v) => v.lang.toLowerCase().startsWith('id'))
  if (id) u.voice = id
  window.speechSynthesis.cancel()
  window.speechSynthesis.speak(u)
}

/** Dipanggil saat kabar baru masuk (SSE) atau dari tombol uji. */
export function beriTahu(kabar: KabarRingkas, s: AksesSetting = readAkses()) {
  if (s.getar && 'vibrate' in navigator) navigator.vibrate([...polaUntuk(kabar)])
  if (s.kedip) kedip()
  if (s.bacakan) {
    const awal = kabar.simulated ? 'Simulasi. ' : ''
    bacakan(
      `${awal}${kabar.headline ?? 'Kabar gunung api baru'}. ${(kabar.text_verbatim ?? '').slice(0, 600)} ` +
        'Sumber MAGMA Indonesia, PVMBG. Gethok Tular bukan kanal peringatan resmi.',
    )
  }
}
