import { useEffect, useState } from 'react'
import QRCode from 'qrcode'

export function QrCode({ value, label }: { value: string; label: string }) {
  const [image, setImage] = useState('')
  const [error, setError] = useState(false)
  useEffect(() => {
    let active = true
    QRCode.toDataURL(value, {
      width: 240,
      margin: 2,
      errorCorrectionLevel: 'M',
    })
      .then((url) => {
        if (active) setImage(url)
      })
      .catch(() => {
        if (active) setError(true)
      })
    return () => {
      active = false
    }
  }, [value])
  if (error) return <p role="alert">Kode QR belum dapat dibuat.</p>
  return image ? (
    <img src={image} alt={label} width={240} height={240} />
  ) : (
    <p role="status">Membuat QR…</p>
  )
}
