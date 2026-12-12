import { act, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { noteSimulatedResponse, setSimulationFromHealth } from '../api/simulation'
import { SimulationWatermark } from './SimulationWatermark'

afterEach(() => {
  act(() => setSimulationFromHealth(false))
})

describe('SimulationWatermark', () => {
  it('tidak tampil saat simulasi mati', () => {
    render(<SimulationWatermark />)
    expect(screen.queryByTestId('simulation-watermark')).not.toBeInTheDocument()
  })

  it('tampil di seluruh layar saat health melaporkan simulasi aktif', () => {
    render(<SimulationWatermark />)
    act(() => setSimulationFromHealth(true))
    expect(screen.getByTestId('simulation-watermark')).toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent('bukan data resmi MAGMA')
  })

  it('tampil begitu ada respons API bertanda simulated', () => {
    render(<SimulationWatermark />)
    act(() => noteSimulatedResponse(true))
    expect(screen.getByTestId('simulation-watermark')).toBeInTheDocument()
  })

  it('hilang lagi setelah simulasi dimatikan', () => {
    render(<SimulationWatermark />)
    act(() => noteSimulatedResponse(true))
    act(() => setSimulationFromHealth(false))
    expect(screen.queryByTestId('simulation-watermark')).not.toBeInTheDocument()
  })
})
