// @vitest-environment jsdom
import { afterEach, describe, expect, it } from 'vitest'
import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import App from './App'
import { initialDemoData } from './data/mockData'
import { useDemoStore } from './store/useDemoStore'

afterEach(() => {
  cleanup()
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
