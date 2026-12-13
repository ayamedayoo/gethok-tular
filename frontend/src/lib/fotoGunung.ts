import daftar from './fotoGunung.json'

export type KreditFoto = {
  pembuat: string
  lisensi: string
  lisensi_url: string | null
  sumber: string
}

const FOTO = daftar as Record<string, KreditFoto>

/** Data kredit foto gunung, atau null bila belum ada foto berlisensi terbuka. */
export function kreditFoto(code: string): KreditFoto | null {
  return FOTO[code.toUpperCase()] ?? null
}

/** Teks kredit singkat: "Foto: Nama, CC BY-SA 4.0". */
export function teksKredit(k: KreditFoto) {
  const lisensi = /public domain|^pd/i.test(k.lisensi)
    ? 'domain publik'
    : k.lisensi
  return `Foto: ${k.pembuat}, ${lisensi}`
}
