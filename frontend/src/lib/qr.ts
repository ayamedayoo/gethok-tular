/** Membaca isi QR tanpa membuka alamat atau menjalankan isi QR. */
export function verificationQr(raw: string): string | null {
  const value = raw.trim()
  if (/^[a-f\d]{4,8}$/i.test(value)) return value.toUpperCase()
  try {
    const url = new URL(value)
    if (!['https:', 'http:'].includes(url.protocol) || !/\/(?:cek|verify)\/?$/.test(url.pathname)) return null
    const code = url.searchParams.get('code') ?? ''
    return /^[a-f\d]{4,8}$/i.test(code) ? code.toUpperCase() : null
  } catch {
    return null
  }
}

export function householdQr(raw: string): string | null {
  const value = raw.trim().toUpperCase()
  return /^[A-Z\d-]{1,20}$/.test(value) ? value : null
}
