import { createRequire } from 'node:module'
const require = createRequire('C:/Users/ASUS/AppData/Roaming/npm/node_modules/hyperframes/package.json')
const puppeteer = require('puppeteer-core')
const OUT = 'D:/Lomba/MAGMA-API-Hackathon-2026/video-tutorial/assets'
const BASE = 'http://localhost:5181'
const browser = await puppeteer.launch({
  executablePath: 'C:/Users/ASUS/.cache/hyperframes/chrome/chrome-headless-shell/win64-158.0.8127.88/chrome-headless-shell-win64/chrome-headless-shell.exe',
  args: ['--no-sandbox'],
})
const tunggu = (ms) => new Promise((r) => setTimeout(r, ms))
async function halaman(w, h, dpr, mobile) {
  const p = await browser.newPage()
  await p.setViewport({ width: w, height: h, deviceScaleFactor: dpr, isMobile: mobile, hasTouch: mobile })
  await p.goto(BASE + '/', { waitUntil: 'networkidle2' })
  await p.evaluate(() => { localStorage.setItem('gt-tur-warga', '1'); localStorage.setItem('gt-tur-petugas', '1') })
  return p
}
async function foto(p, url, nama, { gulir = 0, tunggu: t = 3500, aksi } = {}) {
  await p.goto(BASE + url, { waitUntil: 'networkidle2' })
  await tunggu(t)
  if (aksi) await aksi(p)
  if (gulir) { await p.evaluate((y) => window.scrollTo({ top: y, behavior: 'instant' }), gulir); await tunggu(800) }
  await p.screenshot({ path: `${OUT}/${nama}.png` })
  console.log('ok', nama)
}
const hp = await halaman(390, 844, 2, true)
await foto(hp, '/', 'hp-beranda', { tunggu: 9000 })
await foto(hp, '/', 'hp-panduan', { aksi: async (p) => { await p.evaluate(() => { const el = document.querySelector('[data-tur=panduan]'); window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 70, behavior: 'instant' }) }); await tunggu(600) } })
await foto(hp, '/', 'hp-tur', { aksi: async (p) => { await p.evaluate(() => window.dispatchEvent(new CustomEvent('gt-tur', { detail: 'warga' }))); await tunggu(600); await p.keyboard.press('ArrowRight'); await tunggu(1500) } })
for (const [u, n] of [['/kabar', 'hp-kabar'], ['/lokasi', 'hp-lokasi'], ['/rute', 'hp-rute'], ['/langganan', 'hp-langganan'], ['/cek', 'hp-cek'], ['/keluarga', 'hp-keluarga'], ['/dengar', 'hp-dengar'], ['/akses', 'hp-akses'], ['/gunung/MER', 'hp-merapi']]) await foto(hp, u, n)
const pc = await halaman(1600, 1000, 1.25, false)
await foto(pc, '/', 'pc-beranda', { tunggu: 9000 })
await pc.goto(BASE + '/masuk', { waitUntil: 'networkidle2' }); await tunggu(1500)
await pc.screenshot({ path: `${OUT}/pc-masuk.png` }); console.log('ok pc-masuk')
await pc.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.includes('Operator BPBD')).click())
await tunggu(4000)
await pc.evaluate(() => { const b = [...document.querySelectorAll('button')].find((x) => x.textContent.includes('Lihat urutan kerja')); if (b) b.click() })
await tunggu(1200)
await pc.screenshot({ path: `${OUT}/pc-ops.png` }); console.log('ok pc-ops')
for (const [u, n] of [['/ops/absen', 'pc-absen'], ['/ops/jemput', 'pc-jemput'], ['/ops/kanal', 'pc-kanal'], ['/ops/sains/abu', 'pc-abu'], ['/ops/kentongan', 'pc-kentongan']]) await foto(pc, u, n, { tunggu: 4500 })
await foto(pc, '/papan/3404170', 'pc-papan', { tunggu: 4000 })
await browser.close()
