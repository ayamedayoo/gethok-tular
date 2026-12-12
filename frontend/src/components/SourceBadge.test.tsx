import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { Attribution } from '../api/types'
import { SourceBadge } from './SourceBadge'

const fresh: Attribution = {
  source: 'MAGMA Indonesia, PVMBG',
  fetched_at: new Date(Date.now() - 2 * 60_000).toISOString(),
  source_updated_at: '2026-12-12T05:00:00Z',
  stale: false,
  disclaimer: 'Gethok Tular bukan kanal peringatan resmi PVMBG.',
}

describe('SourceBadge', () => {
  it('menampilkan sumber, waktu terbit dalam WIB, dan keterangan bukan kanal resmi', () => {
    render(<SourceBadge attribution={fresh} />)
    expect(screen.getByText('MAGMA Indonesia, PVMBG')).toBeInTheDocument()
    expect(screen.getByText(/Diterbitkan 12 Des 2026, 12\.00 WIB/)).toBeInTheDocument()
    expect(screen.getByText('Gethok Tular bukan kanal peringatan resmi PVMBG.')).toBeInTheDocument()
    expect(screen.queryByText(/kedaluwarsa/)).not.toBeInTheDocument()
  })

  it('memberi tanda kedaluwarsa saat cache basi (PRD R12)', () => {
    render(<SourceBadge attribution={{ ...fresh, stale: true }} />)
    expect(screen.getByRole('status')).toHaveTextContent('Data mungkin kedaluwarsa, terakhir diperbarui')
  })

  it('tetap menampilkan sumber dan keterangan walau atribusi kosong', () => {
    render(<SourceBadge attribution={null} />)
    expect(screen.getByText('MAGMA Indonesia, PVMBG')).toBeInTheDocument()
    expect(screen.getByText(/bukan kanal peringatan resmi PVMBG/)).toBeInTheDocument()
  })

  it('data simulasi tidak pernah diberi label sumber MAGMA', () => {
    render(<SourceBadge attribution={fresh} simulated />)
    expect(screen.getByText(/bukan data MAGMA/)).toBeInTheDocument()
    expect(screen.queryByText('MAGMA Indonesia, PVMBG')).not.toBeInTheDocument()
  })

  it('memakai waktu terbit item kalau diberikan', () => {
    render(<SourceBadge attribution={fresh} issuedAt="2026-12-11T23:30:00Z" issuedLabel="Laporan terbit" />)
    expect(screen.getByText(/Laporan terbit 12 Des 2026, 06\.30 WIB/)).toBeInTheDocument()
  })
})
