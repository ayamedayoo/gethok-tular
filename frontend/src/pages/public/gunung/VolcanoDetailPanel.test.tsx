import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { describe, expect, it } from 'vitest'
import type { VolcanoDetail } from '../../../api/types'
import { VolcanoDetailPanel } from './VolcanoDetailPanel'

const REKOM_VAR =
  'Masyarakat di sekitar G. Lewotobi Laki-laki dan pengunjung/wisatawan tidak melakukan aktivitas apa pun dalam radius 6 km dari pusat erupsi.'
const REKOM_ZONA = 'Masyarakat ... dalam radius 5 Km dari pusat erupsi ...'

const base: VolcanoDetail = {
  code: 'LWK',
  name: 'Lewotobi Laki-laki',
  level: 3,
  level_text: 'Level III (Siaga)',
  status_since: '2026-10-21T00:00:00Z',
  lat: -8.542,
  lng: 122.775,
  province: 'Nusa Tenggara Timur',
  var_latest: {
    noticenumber: 'LWK-20261212-0600',
    issued_at: '2026-12-12T00:00:00Z',
    period: null,
    visual: 'Gunung api tertutup kabut.',
    seismic: null,
    recommendation: REKOM_VAR,
    url: 'https://magma.esdm.go.id',
  },
  ven_latest: null,
  vona_latest: null,
  official_zone: { NAMOBJ: 'LEWOTOBI LAKI LAKI', REKOM: REKOM_ZONA, RADUM: 5000, TIM: '2024-01-16Z', THNREK: 2024, STSAPI: 3 },
  official_zone_geometry: null,
  zone_mismatch: null,
  magma_url: 'https://magma.esdm.go.id',
}

function renderPanel(v: VolcanoDetail) {
  return render(
    <MemoryRouter>
      <VolcanoDetailPanel volcano={v} attribution={null} simulated={false} />
    </MemoryRouter>,
  )
}

describe('VolcanoDetailPanel', () => {
  it('menampilkan level dan rekomendasi VAR apa adanya', () => {
    renderPanel(base)
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Lewotobi Laki-laki')
    expect(screen.getByText('Level III (Siaga)')).toBeInTheDocument()
    expect(screen.getByText(REKOM_VAR)).toBeInTheDocument()
  })

  it('memberi label tanggal pada zona resmi (PRD F06)', () => {
    renderPanel(base)
    expect(screen.getByRole('heading', { name: /Zona Rekomendasi PVMBG per 16 Jan 2024/ })).toBeInTheDocument()
  })

  it('memperingatkan bila radius VAR berbeda dengan zona di peta, dengan kedua teks verbatim', () => {
    renderPanel({ ...base, zone_mismatch: { var_radius_km: 6, zone_radius_km: 5 } })
    const alert = screen.getByRole('alert')
    expect(alert).toHaveTextContent('berbeda dengan zona di peta. Ikuti rekomendasi terbaru.')
    expect(alert).toHaveTextContent(REKOM_ZONA)
    expect(screen.getByText(REKOM_VAR)).toBeInTheDocument()
  })

  it('selalu menyertakan sumber dan keterangan bukan kanal resmi', () => {
    renderPanel(base)
    expect(screen.getByText('MAGMA Indonesia, PVMBG')).toBeInTheDocument()
    expect(screen.getByText(/bukan kanal peringatan resmi PVMBG/)).toBeInTheDocument()
  })
})
