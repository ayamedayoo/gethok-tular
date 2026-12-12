import { useState } from 'react'
import { useParams } from 'react-router'
import { useData } from '../../api/operations'
import type { Region, Subscription } from '../../api/types'
import { QrCode } from '../../components/QrCode'
import { DataState, Notice, Panel, Screen } from '../../components/Workspace'

export default function LanggananPage() {
  const { regionId } = useParams()
  const [province, setProvince] = useState('34')
  const [city, setCity] = useState('3404')
  const [district, setDistrict] = useState(regionId ?? '3404070')
  const provinces = useData<Region[]>('/api/public/regions/provinces')
  const cities = useData<Region[]>(
    `/api/public/regions/provinces/${province}/cities`,
    Boolean(province),
  )
  const districts = useData<Region[]>(
    `/api/public/regions/cities/${city}/districts`,
    Boolean(city),
  )
  const q = useData<Subscription>(
    `/api/public/subscribe/${district}`,
    Boolean(district),
  )
  const s = q.data?.data
  return (
    <Screen
      title="Langganan kabar"
      subtitle="Informasi sesuai wilayah yang Anda pilih"
    >
      <div className="mx-auto grid max-w-4xl gap-5 md:grid-cols-2">
        <Panel title="Pilih wilayah">
          <label htmlFor="province">Provinsi</label>
          <select
            id="province"
            value={province}
            onChange={(e) => {
              setProvince(e.target.value)
              setCity('')
              setDistrict('')
            }}
          >
            {provinces.data?.data.map((r) => (
              <option value={r.id} key={r.id}>
                {r.name}
              </option>
            ))}
          </select>
          <label className="mt-4" htmlFor="city">
            Kabupaten/kota
          </label>
          <select
            id="city"
            value={city}
            onChange={(e) => {
              setCity(e.target.value)
              setDistrict('')
            }}
          >
            <option value="">Pilih kabupaten/kota</option>
            {cities.data?.data.map((r) => (
              <option value={r.id} key={r.id}>
                {r.name}
              </option>
            ))}
          </select>
          <label className="mt-4" htmlFor="sub-district">
            Kecamatan
          </label>
          <select
            id="sub-district"
            value={district}
            onChange={(e) => setDistrict(e.target.value)}
          >
            <option value="">Pilih kecamatan</option>
            {districts.data?.data.map((r) => (
              <option value={r.id} key={r.id}>
                {r.name}
              </option>
            ))}
          </select>
          {(provinces.error || cities.error || districts.error) && (
            <Notice>Daftar wilayah belum dapat dimuat. Coba muat ulang.</Notice>
          )}
        </Panel>
        <Panel>
          {district ? (
            <DataState pending={q.isPending} error={q.error}>
              {s && (
                <>
                  <h2 className="text-xl font-bold">
                    {districts.data?.data.find((r) => r.id === district)
                      ?.name ?? s.region.name}
                  </h2>
                  <p className="my-3 break-all font-mono text-sm">{s.topic}</p>
                  <QrCode
                    value={s.ntfy_url || s.topic}
                    label={`QR topik ${s.topic}`}
                  />
                  {s.ntfy_url ? (
                    <a className="btn mt-3" href={s.ntfy_url}>
                      Buka di aplikasi ntfy
                    </a>
                  ) : (
                    <Notice>
                      Topik contoh siap dipindai. Alamat server ntfy menunggu
                      integrasi backend.
                    </Notice>
                  )}
                  <p className="mt-4 text-sm text-batu">
                    Gunakan aplikasi ntfy dari F-Droid dan pilih server yang
                    diberikan petugas.
                  </p>
                  <details className="mt-4 text-sm">
                    <summary>Contoh notifikasi</summary>
                    <pre className="mt-3 whitespace-pre-wrap rounded-panel bg-abu p-3 text-xs">
                      [Gunung Merapi] Laporan Aktivitas 12/12 06:00 WIB{'\n'}
                      Lihat rekomendasi lengkap pada halaman kabar.{'\n'}Sumber:
                      MAGMA Indonesia, PVMBG · Bukan kanal peringatan resmi
                      PVMBG
                    </pre>
                  </details>
                </>
              )}
            </DataState>
          ) : (
            <p>Pilih kecamatan untuk melihat topik.</p>
          )}
        </Panel>
      </div>
    </Screen>
  )
}
