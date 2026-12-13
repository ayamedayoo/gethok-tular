import { useLayoutEffect, useRef } from 'react'

/**
 * Tinggi elemen dibuat pas satu layar saat halaman dibuka: dari posisi
 * elemen sampai bawah layar, dikurangi bilah navigasi bawah di ponsel.
 * Dihitung ulang saat layar diputar atau jendela diubah ukurannya.
 */
export function useLayarPenuh<T extends HTMLElement>(aktif: boolean) {
  const ref = useRef<T>(null)
  useLayoutEffect(() => {
    const el = ref.current
    if (!el || !aktif) return
    const ukur = () => {
      const atas = el.getBoundingClientRect().top + window.scrollY
      const navBawah = document.querySelector<HTMLElement>('.bottom-nav')
      const bawah =
        navBawah && getComputedStyle(navBawah).display !== 'none'
          ? navBawah.offsetHeight
          : 0
      const tinggi = Math.max(360, window.innerHeight - atas - bawah)
      el.style.setProperty('--tinggi-layar', `${Math.round(tinggi)}px`)
    }
    ukur()
    window.addEventListener('resize', ukur)
    window.addEventListener('orientationchange', ukur)
    return () => {
      window.removeEventListener('resize', ukur)
      window.removeEventListener('orientationchange', ukur)
      el.style.removeProperty('--tinggi-layar')
    }
  }, [aktif])
  return ref
}
