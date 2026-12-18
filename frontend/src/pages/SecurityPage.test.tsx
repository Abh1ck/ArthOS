// @vitest-environment jsdom
import { afterEach, it, expect, vi } from 'vitest'
import { render, screen, cleanup } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { request } from '../services/api'
import { SecurityPage } from './SecurityPage'

vi.mock('../services/api', async (original) => ({
  ...(await original<typeof import('../services/api')>()),
  useApi: () => ({
    data: { gemini: 'configured', summary: { open_alert_count: 0 }, alerts: [], receipts: [] },
  }),
  request: vi.fn(),
}))

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

it('requires synthetic confirmation and offers manual entry for incomplete extraction', async () => {
  const user = userEvent.setup()
  vi.spyOn(window, 'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true)
  vi.mocked(request).mockResolvedValue({
    outcome: 'incomplete', claim: { sender: 'Demo sender' }, missing: ['reference', 'amount_paise'],
    candidates: [], allocations: [], settlements: [], existing_receipts: [],
  })
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter><SecurityPage /></MemoryRouter>
    </QueryClientProvider>,
  )
  const input = screen.getByLabelText(/synthetic JPEG/)
  const file = new File(['test'], 'demo.png', { type: 'image/png' })
  await user.upload(input, file)
  expect(request).not.toHaveBeenCalled()
  await user.upload(input, file)
  expect(await screen.findByText('Enter the claim manually.')).toBeTruthy()
  expect(request).toHaveBeenCalledWith('/receipts/extract?synthetic=true', file)
  expect(screen.getByText(/Missing or unclear.*Reference.*Amount/)).toBeTruthy()
  expect(screen.getByText(/Demo sender/)).toBeTruthy()
})
