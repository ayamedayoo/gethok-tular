export type LangkahTur = {
  target?: string
  judul: string
  isi: string
  rute?: string
}

export const EVENT_TUR = 'gt-tur'
const kunci = (nama: string) => `gt-tur-${nama}`

export function sudahTur(nama: string): boolean {
  try {
    return localStorage.getItem(kunci(nama)) === '1'
  } catch {
    return true
  }
}

export function tandaiTur(nama: string) {
  try {
    localStorage.setItem(kunci(nama), '1')
  } catch {
    /* mode privat: abaikan */
  }
}

export function mulaiTur(nama: string) {
  window.dispatchEvent(new CustomEvent(EVENT_TUR, { detail: nama }))
}
