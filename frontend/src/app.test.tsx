// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import App from './App'
import { initialDemoData } from './data/mockData'
import { useConversationStore } from './store/useConversationStore'
import { useDemoStore } from './store/useDemoStore'

const matchMediaDescriptor = Object.getOwnPropertyDescriptor(window, 'matchMedia')

afterEach(() => {
  cleanup()
  localStorage.removeItem('arthos-theme')
  localStorage.removeItem('arthos-demo-conversations')
  document.documentElement.removeAttribute('data-theme')
  if (matchMediaDescriptor) Object.defineProperty(window, 'matchMedia', matchMediaDescriptor)
  else Reflect.deleteProperty(window, 'matchMedia')
  useConversationStore.setState({ conversations: [], activeConversationId: null, loading: false, error: null })
  useDemoStore.setState({
    data: structuredClone(initialDemoData),
    updateApproval: useDemoStore.getState().updateApproval,
    recordPayment: useDemoStore.getState().recordPayment,
    updateMerchant: useDemoStore.getState().updateMerchant,
  })
  window.history.pushState({}, '', '/')
})

describe('workspace interactions', () => {
  it('navigates between workspace pages from the sidebar', async () => {
    window.history.pushState({}, '', '/dashboard')
    const user = userEvent.setup()
    render(<App />)

    await user.click(screen.getByRole('link', { name: /payment recovery/i }))
    expect(await screen.findByRole('heading', { name: /bring dues back in view/i })).toBeTruthy()
    expect(window.location.pathname).toBe('/recovery')
  })

  it('renders every existing route', async () => {
    const routes: [string, string][] = [
      ['/', 'More clarity'],
      ['/login', 'Welcome to your'],
      ['/onboarding', 'A workspace that'],
      ['/dashboard', 'Good morning, Rajesh'],
      ['/assistant', 'Good morning, Rajesh'],
      ['/finance', 'Know where you stand'],
      ['/recovery', 'Bring dues back in view'],
      ['/reconciliation', 'Make every payment add up'],
      ['/security', 'Review receipts with care'],
      ['/growth', 'Find the signal in your sales'],
      ['/voice', 'Talk through the numbers'],
      ['/transactions', 'Your payment ledger'],
      ['/reports', 'Useful numbers, clearly presented'],
      ['/approvals', 'You’re in control'],
      ['/settings', 'Your workspace preferences'],
    ]

    for (const [path, heading] of routes) {
      cleanup()
      window.history.pushState({}, '', path)
      render(<App />)
      const pageHeading = await screen.findByRole('heading', { level: 1 })
      expect(pageHeading.textContent).toContain(heading)
    }
  })

  it('uses the system theme first and persists explicit theme changes', async () => {
    localStorage.removeItem('arthos-theme')
    Object.defineProperty(window, 'matchMedia', {
      configurable: true,
      value: vi.fn().mockReturnValue({ matches: true }),
    })
    window.history.pushState({}, '', '/dashboard')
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

  it('shows real microphone unavailability without simulating recording or transcription', async () => {
    window.history.pushState({}, '', '/voice')
    render(<App />)

    expect(await screen.findByText('Live transcription unavailable')).toBeTruthy()
    expect(screen.getByText('This browser does not support local microphone recording.')).toBeTruthy()
    expect(screen.queryByText('No audio is being captured.')).toBeNull()
  })

  it('creates, searches, restores, renames, and confirms local conversations', async () => {
    window.history.pushState({}, '', '/assistant')
    const user = userEvent.setup()
    render(<App />)

    await user.click(screen.getByRole('button', { name: 'History' }))
    await user.click(screen.getAllByRole('button', { name: 'New conversation' })[0])
    await user.type(screen.getByRole('textbox', { name: 'Message ArthOS' }), 'How much cash will I have next week?')
    await user.click(screen.getByRole('button', { name: 'Send message' }))
    expect(await screen.findByText(/Demo preview: based on synthetic records/)).toBeTruthy()

    await user.click(screen.getByRole('button', { name: 'New conversation' }))
    await user.type(screen.getByRole('textbox', { name: 'Message ArthOS' }), 'Which customers should I follow up with?')
    await user.click(screen.getByRole('button', { name: 'Send message' }))
    expect(await screen.findByText('Which customers should I follow up with?')).toBeTruthy()

    await user.click(screen.getByRole('button', { name: 'History' }))
    expect(screen.getByRole('heading', { name: 'Today' })).toBeTruthy()
    await user.click(screen.getByRole('button', { name: /How much cash.*(?:AM|PM)/ }))
    expect(screen.getByText('How much cash will I have next week?')).toBeTruthy()

    await user.click(screen.getByRole('button', { name: 'History' }))
    await user.click(screen.getByRole('button', { name: 'Rename How much cash will I have next week?' }))
    const titleInput = screen.getByRole('textbox', { name: 'Conversation title' })
    await user.clear(titleInput)
    await user.type(titleInput, 'Cash plan')
    await user.click(screen.getByRole('button', { name: 'Save conversation title' }))
    expect(await screen.findByRole('button', { name: 'Rename Cash plan' })).toBeTruthy()

    const search = screen.getByRole('textbox', { name: 'Search conversations' })
    await user.type(search, 'Cash plan')
    expect(screen.getByText('Cash plan')).toBeTruthy()
    expect(screen.queryByRole('button', { name: /Which customers/ })).toBeNull()
    await user.click(screen.getByRole('button', { name: 'Delete Cash plan' }))
    expect(screen.getByRole('alertdialog')).toBeTruthy()
    await user.click(screen.getByRole('button', { name: 'Delete conversation' }))
    expect(await screen.findByText('No conversations found')).toBeTruthy()
  }, 10000)

  it('approves an action locally and moves it into action history', async () => {
    window.history.pushState({}, '', '/approvals')
    const user = userEvent.setup()
    render(<App />)
    const card = screen.getAllByText('Send payment reminder')[0].closest('article')
    expect(card).toBeTruthy()
    await user.click(within(card as HTMLElement).getByRole('button', { name: /approve locally/i }))

    expect(await screen.findByText(/action approved locally/i)).toBeTruthy()
    expect(useDemoStore.getState().data.approvals.find((item) => item.id === 'APR-041')?.status).toBe('Approved')
    expect(screen.getByText('Approved in this demo').parentElement?.textContent).toContain('1')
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
