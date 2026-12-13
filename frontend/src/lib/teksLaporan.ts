const ENTITAS: Record<string, string> = {
  nbsp: ' ',
  amp: '&',
  lt: '<',
  gt: '>',
  quot: '"',
  apos: "'",
  ndash: '–',
  mdash: '—',
  hellip: '…',
  deg: '°',
}

/**
 * Teks laporan MAGMA kadang berisi markup HTML dari editor PVMBG (<p style=...>, &nbsp;).
 * Tampilkan sebagai teks biasa: paragraf menjadi baris baru, entitas diterjemahkan.
 * Isi kalimat tidak diubah; markup tidak pernah dirender sebagai HTML.
 */
export function teksLaporan(teks: string | null | undefined): string {
  if (!teks) return ''
  if (!/[<&]/.test(teks)) return teks
  const t = teks
    .replace(/<!--[\s\S]*?-->/g, '')
    .replace(/<\s*(br|\/p|\/li|\/div|\/h[1-6])\s*\/?>/gi, '\n')
    .replace(/<[^>]+>/g, '')
    .replace(/&#(\d+);/g, (_, n: string) => String.fromCodePoint(Number(n)))
    .replace(/&#x([0-9a-f]+);/gi, (_, n: string) => String.fromCodePoint(parseInt(n, 16)))
    .replace(/&([a-z]+);/gi, (m, n: string) => ENTITAS[n.toLowerCase()] ?? m)
  return t
    .split('\n')
    .map((b) => b.replace(/[ \t\u00a0]+/g, ' ').trim())
    .filter(Boolean)
    .join('\n')
}
