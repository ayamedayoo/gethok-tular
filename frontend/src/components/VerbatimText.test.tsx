import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { VerbatimText } from './VerbatimText'

describe('teks sumber yang dapat dibuka', () => {
  it('mempertahankan seluruh teks dan baris baru ketika dilipat maupun dibuka', async () => {
    const text =
      'Rekomendasi sumber asli.\n' +
      'Jangan melakukan aktivitas di wilayah yang ditetapkan. '.repeat(4)
    const { container } = render(<VerbatimText text={text} />)
    expect(container.querySelector('p')?.textContent).toBe(text)
    const button = screen.getByRole('button', { name: 'Selengkapnya' })
    expect(button).toHaveAttribute('aria-expanded', 'false')
    await userEvent.click(button)
    expect(
      screen.getByRole('button', { name: 'Tutup keterangan' }),
    ).toHaveAttribute('aria-expanded', 'true')
    expect(container.querySelector('p')?.textContent).toBe(text)
    expect(container.querySelector('.line-clamp-2')).toBeNull()
  })
  it('menampilkan keterangan pendek secara langsung', () => {
    render(<VerbatimText text="Tinggi" />)
    expect(screen.getByText('Tinggi')).toBeInTheDocument()
    expect(screen.queryByRole('button')).toBeNull()
  })
})
