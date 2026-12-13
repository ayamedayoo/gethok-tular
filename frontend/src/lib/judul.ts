import { useEffect } from 'react'
import { useLocation } from 'react-router'

/**
 * Judul tab mengikuti judul halaman (h1) agar pembaca layar dan tab peramban
 * menyebut halaman yang sedang dibuka, bukan selalu "Gethok Tular".
 */
export function useJudulHalaman(akhiran = 'Gethok Tular') {
  const { pathname } = useLocation()
  useEffect(() => {
    const main = document.getElementById('isi') ?? document.body
    const set = () => {
      const h1 = main.querySelector('h1')?.textContent?.trim()
      const judul = h1 ? `${h1} · ${akhiran}` : akhiran
      if (document.title !== judul) document.title = judul
    }
    set()
    const mo = new MutationObserver(set)
    mo.observe(main, { childList: true, subtree: true, characterData: true })
    return () => mo.disconnect()
  }, [pathname, akhiran])
}
