// @vitest-environment jsdom
import { afterEach, it, expect, vi } from 'vitest'
import { render, screen, cleanup } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { VoicePage } from './VoicePage'
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})
it('supports editable text when recognition is unavailable', async () => {
  render(
    <MemoryRouter>
      <VoicePage />
    </MemoryRouter>,
  )
  expect(screen.getByText(/speech unavailable/i)).toBeTruthy()
  await userEvent.setup().type(screen.getByRole('textbox'), 'Cash')
  expect((screen.getByRole('textbox') as HTMLTextAreaElement).value).toBe('Cash')
})
it('surfaces a microphone denial without fabricating a transcript', async () => {
  vi.stubGlobal(
    'SpeechRecognition',
    class {
      onerror!: (e: { error: string }) => void
      start() {
        this.onerror({ error: 'not-allowed' })
      }
      abort() {}
    },
  )
  render(
    <MemoryRouter>
      <VoicePage />
    </MemoryRouter>,
  )
  await userEvent.setup().click(screen.getByRole('button', { name: 'Request microphone access' }))
  expect(await screen.findByText('Microphone permission was denied.')).toBeTruthy()
  expect((screen.getByRole('textbox') as HTMLTextAreaElement).value).toBe('')
})
