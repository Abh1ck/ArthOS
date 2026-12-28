// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { login, logout, request, chat, money, useSession } from './services/api'
import { useWork } from './services/work'
import App from './App'
import { initialDemoData } from './data/mockData'
import { useConversationStore } from './store/useConversationStore'
import { useDemoStore } from './store/useDemoStore'

const matchMediaDescriptor = Object.getOwnPropertyDescriptor(window, 'matchMedia')

afterEach(() => {
  cleanup()
  logout()
  vi.unstubAllGlobals()
  localStorage.removeItem('arthos-theme')
  localStorage.removeItem('arthos-demo-conversations')
  document.documentElement.removeAttribute('data-theme')
  if (matchMediaDescriptor) Object.defineProperty(window, 'matchMedia', matchMediaDescriptor)
  else Reflect.deleteProperty(window, 'matchMedia')
  useConversationStore.setState({
    conversations: [],
    activeConversationId: null,
    loading: false,
    error: null,
  })
  useDemoStore.setState({
    data: structuredClone(initialDemoData),
    updateApproval: useDemoStore.getState().updateApproval,
    recordPayment: useDemoStore.getState().recordPayment,
    updateMerchant: useDemoStore.getState().updateMerchant,
  })
  window.history.pushState({}, '', '/')
})

describe('workspace interactions', () => {
  it('protects the dashboard and preserves the theme control', async () => {
    window.history.pushState({}, '', '/dashboard')
    render(<App />)
    expect(await screen.findByLabelText('Demo login key')).toBeTruthy()
    expect(window.location.pathname).toBe('/login')
  })

  it('associates active agents with the request and clears them when chat finishes', async () => {
    vi.useFakeTimers()
    try {
      let complete!: (response: Response) => void
      const deferred = new Promise<Response>(resolve => { complete = resolve })
      const fetcher = vi.fn()
        .mockResolvedValueOnce(Response.json({ access_token: 'demo-token', expires_in: 60 }))
        .mockReturnValueOnce(deferred)
        .mockResolvedValueOnce(Response.json(['finance']))
      vi.stubGlobal('fetch', fetcher)
      await login('merchant', 'owner', 'test-key')
      const result = chat('cash')
      const { execution_id } = JSON.parse(fetcher.mock.calls[1][1].body)
      expect(useWork.getState().jobs[execution_id].names).toEqual([])
      await vi.advanceTimersByTimeAsync(151)
      expect(fetcher.mock.calls[2][0]).toContain('/activity/' + execution_id)
      expect(useWork.getState().jobs[execution_id]).toEqual({ surface: 'assistant', names: ['finance'] })
      complete(Response.json({ answer: 'answer', results: {} }))
      await result
      await vi.advanceTimersByTimeAsync(600)
      expect(fetcher).toHaveBeenCalledTimes(3)
      expect(useWork.getState().jobs).toEqual({})
    } finally {
      vi.useRealTimers()
    }
  })

  it('exchanges credentials once and sends only a bearer for chat', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(Response.json({ access_token: 'demo-token', expires_in: 60 }))
      .mockResolvedValueOnce(Response.json({ answer: 'answer', results: {} }))
      .mockResolvedValueOnce(Response.json({}, { status: 401 }))
    vi.stubGlobal('fetch', fetcher)
    await login('merchant', 'owner', 'test-key')
    expect((await chat('cash', 'Hindi')).answer).toBe('answer')
    expect(fetcher.mock.calls[0][1].headers['X-Demo-Login-Key']).toBe('test-key')
    expect(fetcher.mock.calls[1][1].headers).toEqual({
      'Content-Type': 'application/json',
      Authorization: 'Bearer demo-token',
    })
    expect(JSON.parse(fetcher.mock.calls[1][1].body)).toEqual({
      question: 'cash', language: 'Hindi',
      execution_id: expect.stringMatching(/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/),
    })
    await expect(request('/me')).rejects.toThrow()
    expect(useSession.getState().token).toBeNull()
    expect(money(12345)).toContain('123.45')
  })

  it('loads authenticated navigation and displays backend errors with retry', async () => {
    useSession.setState({ token: 'test', expires: Date.now() + 60000 })
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => {
        if (url.endsWith('/me'))
          return Response.json({ merchant: { name: 'Test store', owner_name: 'Owner' } })
        if (url.includes('/approvals')) return Response.json({ total: 0, items: [] })
        return Response.json({ error: { message: 'Backend unavailable' } }, { status: 503 })
      }),
    )
    window.history.pushState({}, '', '/dashboard')
    render(<App />)
    expect(await screen.findByText('Backend unavailable')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Retry' })).toBeTruthy()
    await userEvent.setup().click(screen.getByRole('link', { name: 'Voice Assistant' }))
    expect(await screen.findByText('Editable transcript')).toBeTruthy()
  })

  it('uses the system theme first and persists explicit theme changes', async () => {
    localStorage.removeItem('arthos-theme')
    Object.defineProperty(window, 'matchMedia', {
      configurable: true,
      value: vi.fn().mockReturnValue({ matches: true }),
    })
    window.history.pushState({}, '', '/login')
    const user = userEvent.setup()
    render(<App />)

    expect(document.documentElement.dataset.theme).toBe('dark')
    await user.click(screen.getByRole('button', { name: 'Switch to light mode' }))
    expect(document.documentElement.dataset.theme).toBe('light')
    expect(localStorage.getItem('arthos-theme')).toBe('light')
    await user.click(screen.getByRole('button', { name: 'Switch to dark mode' }))
    expect(document.documentElement.dataset.theme).toBe('dark')
    expect(localStorage.getItem('arthos-theme')).toBe('dark')
    await user.click(screen.getByRole('button', { name: 'Switch to light mode' }))
    cleanup()
    render(<App />)
    expect(document.documentElement.dataset.theme).toBe('light')
  })

  it('updates invoice, customer balance and ledger together for a simulated payment', () => {
    expect(useDemoStore.getState().recordPayment('INV-2048', 1000)).toBe(true)
    const state = useDemoStore.getState().data
    expect(state.invoices.find((item) => item.id === 'INV-2048')?.paidAmount).toBe(5000)
    expect(state.customers.find((item) => item.id === 'C-101')?.outstanding).toBe(7500)
    expect(state.payments[0].amount).toBe(1000)
    expect(state.payments[0].reference).toBe('DEMO-PREVIEW')
  })

  it('rejects invalid demo payments without changing the ledger', () => {
    expect(useDemoStore.getState().recordPayment('INV-2048', 0)).toBe(false)
    expect(useDemoStore.getState().data.payments).toHaveLength(initialDemoData.payments.length)
  })

  it('records a customer payment promise on the shared invoice', () => {
    expect(useDemoStore.getState().recordPromise('INV-2048', '2026-12-20')).toBe(true)
    const invoice = useDemoStore.getState().data.invoices.find((item) => item.id === 'INV-2048')
    expect(invoice?.status).toBe('Promise to pay')
    expect(invoice?.promisedAt).toBe('2026-12-20')
  })
})
