import { createRequire } from 'node:module'
const require = createRequire('C:/Users/ASUS/AppData/Roaming/npm/node_modules/hyperframes/package.json')
const puppeteer = require('puppeteer-core')
const OUT = 'D:/Lomba/MAGMA-API-Hackathon-2026/video-tutorial/assets'
const BASE = 'http://localhost:5181'
const browser = await puppeteer.launch({ executablePath: 'C:/Users/ASUS/.cache/hyperframes/chrome/chrome-headless-shell/win64-158.0.8127.88/chrome-headless-shell-win64/chrome-headless-shell.exe', args: ['--no-sandbox'] })
const tunggu = (ms) => new Promise((r) => setTimeout(r, ms))
async function halaman(w, h, dpr, mobile) {
  const p = await browser.newPage()
  await p.setViewport({ width: w, height: h, deviceScaleFactor: dpr, isMobile: mobile, hasTouch: mobile })
  await p.goto(BASE + '/', { waitUntil: 'networkidle2' })
  await p.evaluate(() => { localStorage.setItem('gt-tur-warga', '1'); localStorage.setItem('gt-tur-petugas', '1') })
  return p
}
async function foto(p, url, nama, t = 3500) {
  try {
    await p.goto(BASE + url, { waitUntil: 'networkidle2', timeout: 60000 }); await tunggu(t)
    await p.screenshot({ path: `${OUT}/${nama}.png` }); console.log('ok', nama)
  } catch (e) { console.log('GAGAL', nama, e.message.slice(0, 80)) }
}
const hp = await halaman(390, 844, 2, true)
for (const [u, n] of [['/dampak', 'hp-dampak'], ['/belajar', 'hp-belajar'], ['/wisata/MER', 'hp-wisata'], ['/log', 'hp-log'], ['/papan/3404170', 'hp-papan']]) await foto(hp, u, n)
const pc = await halaman(1600, 1000, 1.25, false)
await pc.goto(BASE + '/masuk', { waitUntil: 'networkidle2' }); await tunggu(1500)
await pc.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.includes('Operator BPBD')).click())
await tunggu(4000)
for (const [u, n] of [['/ops/zona', 'pc-zona'], ['/ops/posko', 'pc-posko'], ['/ops/logistik', 'pc-logistik'], ['/ops/gladi', 'pc-gladi'], ['/ops/kerusakan', 'pc-kerusakan'], ['/ops/jalan', 'pc-jalan'], ['/ops/sains/lahar', 'pc-lahar'], ['/ops/sains/rantai', 'pc-rantai'], ['/ops/sains/guncangan', 'pc-guncangan'], ['/ops/simulasi', 'pc-simulasi']]) await foto(pc, u, n, 4500)
await browser.close()
