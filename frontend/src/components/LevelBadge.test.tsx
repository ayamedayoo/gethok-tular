import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { LevelBlock, LevelPill } from './LevelBadge'

describe('LevelBadge', () => {
  it('blok level menampilkan angka Romawi dan disembunyikan dari pembaca layar', () => {
    const { container } = render(<LevelBlock level={4} />)
    const block = container.firstElementChild
    expect(block).toHaveTextContent('IV')
    expect(block).toHaveAttribute('aria-hidden', 'true')
  })

  it('pil level menampilkan teks status apa adanya dari sumber', () => {
    render(<LevelPill level={3} text="Level III (Siaga)" />)
    expect(screen.getByText('Level III (Siaga)')).toBeInTheDocument()
  })
})
