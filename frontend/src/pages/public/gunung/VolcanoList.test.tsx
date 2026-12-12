import userEvent from '@testing-library/user-event'
import { render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { describe, expect, it } from 'vitest'
import { VOLCANOES } from '../../../api/mock/data/volcanoes'
import { VolcanoList } from './VolcanoList'

function renderList(props: Partial<Parameters<typeof VolcanoList>[0]> = {}) {
  return render(
    <MemoryRouter>
      <VolcanoList
        volcanoes={VOLCANOES}
        query=""
        onQuery={() => {}}
        level={null}
        onLevel={() => {}}
        {...props}
      />
    </MemoryRouter>,
  )
}

describe('VolcanoList', () => {
  it('menampilkan level setiap gunung persis setelah membuka seluruh daftar', async () => {
    renderList()
    expect(screen.getAllByRole('link')).toHaveLength(6)
    await userEvent.click(
      screen.getByRole('button', { name: 'Lihat semua 24 gunung' }),
    )
    for (const v of VOLCANOES) {
      const link = screen.getByRole('link', {
        name: new RegExp(`^${v.name}, `),
      })
      expect(link).toHaveAccessibleName(
        expect.stringContaining(`${v.name}, ${v.level_text},`),
      )
      const section = link.closest('section')!
      expect(
        within(section).getByRole('heading', { level: 3 }),
      ).toHaveTextContent(v.level_text)
    }
  })

  it('mengurutkan kelompok dari level tertinggi', async () => {
    renderList()
    await userEvent.click(
      screen.getByRole('button', { name: 'Lihat semua 24 gunung' }),
    )
    const headings = screen
      .getAllByRole('heading', { level: 3 })
      .map((h) => h.textContent)
    expect(headings).toEqual([
      'Level III (Siaga)',
      'Level II (Waspada)',
      'Level I (Normal)',
    ])
  })

  it('menyaring menurut nama atau provinsi', () => {
    renderList({ query: 'lewo' })
    const names = screen
      .getAllByRole('link')
      .map((a) => a.getAttribute('aria-label')?.split(',')[0])
    expect(names).toEqual(['Lewotobi Laki-laki', 'Ili Lewotolok'])
  })

  it('memberi jalan keluar saat pencarian kosong', () => {
    renderList({ query: 'tidak ada' })
    expect(screen.getByText(/Tidak ada gunung yang cocok/)).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'Tampilkan semua gunung' }),
    ).toBeInTheDocument()
  })
})
