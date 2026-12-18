// @vitest-environment jsdom
import { afterEach, it, expect, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { LoginPage } from './LoginPage'

vi.mock('../components/ThemeToggle', () => ({ ThemeToggle: () => null }))
afterEach(() => {
  cleanup()
  sessionStorage.clear()
  vi.unstubAllGlobals()
  window.history.replaceState({}, '', '/')
})

function show(path: string) {
  render(<MemoryRouter initialEntries={[path]}><LoginPage /></MemoryRouter>)
}

it('allows retry of a failed availability check without showing false configuration errors', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValueOnce(new TypeError())
    .mockResolvedValueOnce(Response.json({ enabled: true })))
  show('/login')
  await userEvent.click(await screen.findByText('Retry Google sign-in check'))
  expect(await screen.findByText('Continue with Google')).toBeTruthy()
})

it('checks confirmation before advancing registration', async () => {
  const fetch = vi.fn().mockResolvedValue(Response.json({ enabled: true }))
  vi.stubGlobal('fetch', fetch)
  show('/register')
  expect(await screen.findByText('Continue with Google')).toBeTruthy()
  const user = userEvent.setup()
  for (const [name, value] of Object.entries({
    name: 'Demo', phone: '9999999999', email: 'test@example.org',
    password: 'test password', confirm: 'other password',
  })) await user.type(document.querySelector('input[name=' + name + ']')!, value)
  await user.click(screen.getByText('Next'))
  expect(screen.getByRole('alert').textContent).toMatch(/Passwords do not match/)
  expect(fetch).toHaveBeenCalledTimes(1)
})

it('rejects a mismatched state locally and preserves the Google option', async () => {
  window.history.replaceState({}, '', '/oauth/callback?state=wrong&code=test')
  sessionStorage.setItem('state', 'expected')
  sessionStorage.setItem('proof', 'test')
  const fetch = vi.fn().mockResolvedValue(Response.json({ enabled: true }))
  vi.stubGlobal('fetch', fetch)
  show('/oauth/callback')
  expect(await screen.findByText('Continue with Google')).toBeTruthy()
  expect(screen.getByRole('alert')).toBeTruthy()
  expect(fetch).toHaveBeenCalledTimes(1)
  expect(location.search).toBe('')
  expect(sessionStorage.getItem('proof')).toBeNull()
})

it('requires explicit linking before opening an existing workspace', async () => {
  window.history.replaceState({}, '', '/oauth/callback?state=test&code=test')
  sessionStorage.setItem('state', 'test')
  sessionStorage.setItem('proof', 'sample')
  vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce(Response.json({ enabled: true }))
    .mockResolvedValueOnce(Response.json({ link_ticket: 'sample', email: 'test@example.org' })))
  show('/oauth/callback')
  expect(await screen.findByText('Link Google and sign in')).toBeTruthy()
  expect(sessionStorage.getItem('arthos-token')).toBeNull()
})
