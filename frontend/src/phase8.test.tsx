// @vitest-environment jsdom
import { it, expect, afterEach, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { prefer, t } from './i18n'
import { Languages } from './Languages'
import { command, detect } from './services/munshi'
import { phrases } from './phrases'
import { Avatar } from './components/Owner'
import { empty } from './services/owner'

afterEach(() => {
  cleanup()
  prefer('English')
})
it('persists the preferred locale and changes localized controls without altering reference values', async () => {
  render(<Languages />)
  const user = userEvent.setup()
  await user.selectOptions(screen.getByRole('combobox'), 'Hindi')
  expect(document.documentElement.lang).toBe('hi')
  expect(t('Outstanding dues')).toBe('बकाया राशि')
  await user.selectOptions(screen.getByRole('combobox'), 'Kannada')
  expect(localStorage.getItem('arthos-language')).toBe('Kannada')
  expect(t('Invoice revenue')).toBe('ಬಿಲ್ ಆದಾಯ')
  expect(t('INV-2026-001')).toBe('INV-2026-001')
  expect(
    Object.values(phrases).every((pair) => pair.length === 2 && pair.every((v) => v.trim().length)),
  ).toBe(true)
})
it('detects scripts and common Hinglish without guessing ambiguous transcripts', () => {
  expect(detect('ಬಾಕಿ ಎಷ್ಟು', 'Hindi')).toBe('Kannada')
  expect(detect('मेरा बकाया', 'Kannada')).toBe('Hindi')
  expect(detect('kitna baki hai', 'English')).toBe('Hindi')
  expect(detect('What is due?', 'Hindi')).toBe('English')
  expect(detect('500', 'Kannada')).toBe('Kannada')
})
it('routes a payment to a review form without posting a transaction', () => {
  const event = vi.fn()
  const fetch = vi.spyOn(window, 'fetch')
  window.addEventListener('payment', event)
  try {
    expect(command('Rahul ne 500 pay kiye')).toBe(true)
    expect(event.mock.calls[0][0].detail.search).toBe('Rahul')
    expect(command('What is my cash balance?')).toBe(false)
    expect(fetch).not.toHaveBeenCalled()
  } finally {
    window.removeEventListener('payment', event)
    fetch.mockRestore()
  }
})
it('uses initials until the owner supplies a photo', () => {
  render(
    <Avatar
      owner={{
        ...empty,
        name: 'Test Owner',
        email: 'owner@example.org',
        demo: false,
        password_enabled: true,
      }}
    />,
  )
  expect(screen.getByText('TO')).toBeTruthy()
})
