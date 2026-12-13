import { useEffect, useId, useRef, useState } from 'react'
import { Camera, ImagePlus, ScanLine, X } from 'lucide-react'

/** Kamera hanya diminta setelah tombol ditekan. Berkas dibaca lokal dan tidak diunggah. */
export function QrScanner({ onScan, label = 'Pindai QR' }: { onScan: (text: string) => void; label?: string }) {
  const [active, setActive] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const video = useRef<HTMLVideoElement>(null)
  const callback = useRef(onScan)
  const file = useRef<HTMLInputElement>(null)
  const id = useId()
  useEffect(() => { callback.current = onScan }, [onScan])
  useEffect(() => {
    const element = video.current
    if (!active || !element) return
    let alive = true
    let stop: (() => void) | undefined
    import('@zxing/browser').then(async ({ BrowserQRCodeReader }) => {
      if (!alive) return
      const reader = new BrowserQRCodeReader()
      const controls = await reader.decodeFromVideoDevice(undefined, element, (result, _, controls) => {
        if (!result || !alive) return
        controls.stop()
        callback.current(result.getText())
        setActive(false)
      })
      if (alive) stop = () => controls.stop()
      else controls.stop()
    }).catch(() => {
      if (alive) {
        setError('Kamera tidak tersedia atau izin ditolak. Pilih gambar QR atau isi secara manual.')
        setActive(false)
      }
    })
    return () => {
      alive = false
      stop?.()
      const stream = element.srcObject
      if (typeof MediaStream !== 'undefined' && stream instanceof MediaStream) stream.getTracks().forEach((track) => track.stop())
    }
  }, [active])
  async function read(file: File) {
    setError('')
    if (!file.type.startsWith('image/') || file.size > 8 * 1024 * 1024) {
      setError('Pilih gambar QR, maksimal 8 MB.')
      return
    }
    setActive(false)
    setBusy(true)
    const url = URL.createObjectURL(file)
    try {
      const { BrowserQRCodeReader } = await import('@zxing/browser')
      const result = await new BrowserQRCodeReader().decodeFromImageUrl(url).catch(async () => {
        // Gambar QR digital dapat dibaca langsung dari kisi modulnya.
        const { DecodeHintType } = await import('@zxing/library')
        const hints = new Map([[DecodeHintType.PURE_BARCODE, true]])
        return new BrowserQRCodeReader(hints).decodeFromImageUrl(url)
      })
      callback.current(result.getText())
    } catch {
      setError('QR belum terbaca. Pilih gambar yang lebih jelas atau isi secara manual.')
    } finally {
      URL.revokeObjectURL(url)
      setBusy(false)
    }
  }
  return <div className="qr-reader">
    <div className="flex flex-wrap gap-2">
      <button type="button" className="btn-secondary" disabled={busy} aria-expanded={active} aria-controls={id}
        onClick={() => { setError(''); setActive(!active) }}>
        {active ? <X aria-hidden="true" /> : <Camera aria-hidden="true" />}{active ? 'Tutup kamera' : label}
      </button>
      <button type="button" className="btn-secondary" disabled={busy} onClick={() => file.current?.click()}>
        <ImagePlus aria-hidden="true" />{busy ? 'Membaca QR…' : 'Pilih gambar QR'}
      </button>
      <input ref={file} hidden type="file" accept="image/*" aria-label="Gambar QR" tabIndex={-1}
        onChange={(e) => { const image = e.target.files?.[0]; if (image) void read(image); e.target.value = '' }} />
    </div>
    <div id={id}>{active && <div className="qr-camera">
      <video ref={video} autoPlay muted playsInline aria-label="Kamera pemindai QR" />
      <span className="qr-guide" aria-hidden="true"><ScanLine /></span>
      <p>Arahkan QR ke tengah bingkai</p>
    </div>}</div>
    {error && <p className="field-error" role="alert">{error}</p>}
  </div>
}
