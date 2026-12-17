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

it('uses the selected recognition language and permits corrections before submission', async () => {
  const start = vi.fn()
  const stop = vi.fn()
  vi.stubGlobal(
    'SpeechRecognition',
    class {
      lang = ''
      onresult!: (event: { results: { transcript: string; confidence: number }[][] }) => void
      onend!: () => void
      start() {
        start(this.lang)
        this.onresult({ results: [[{ transcript: 'ಬಾಕಿ', confidence: 0.5 }]] })
      }
      stop() {
        stop()
        this.onend()
      }
      abort() {}
    },
  )
  const user = userEvent.setup()
  render(
    <MemoryRouter>
      <VoicePage />
    </MemoryRouter>,
  )
  await user.selectOptions(screen.getByRole('combobox'), 'Kannada')
  await user.click(screen.getByRole('button', { name: 'Request microphone access' }))
  expect(start).toHaveBeenCalledWith('kn-IN')
  expect(screen.getByRole('alert').textContent).toMatch(/Review the transcript/)
  await user.click(screen.getByRole('button', { name: 'Stop recording' }))
  expect(stop).toHaveBeenCalledOnce()
  const input = screen.getByRole('textbox') as HTMLTextAreaElement
  expect(input.value).toBe('ಬಾಕಿ')
  await user.type(input, '?')
  expect(input.value).toBe('ಬಾಕಿ?')
})

it('sends a reviewed Hindi answer to browser playback and stops it on request', async () => {
  const { beginSession, logout } = await import('../services/api')
  const speak = vi.fn(),
    cancel = vi.fn()
  vi.stubGlobal('speechSynthesis', { speak, cancel })
  vi.stubGlobal(
    'SpeechSynthesisUtterance',
    class {
      text: string
      constructor(text: string) {
        this.text = text
      }
    },
  )
  const fetchMock = vi
    .fn()
    .mockResolvedValue(Response.json({ conversation_id: 'test', language: 'Hindi', answer: 'बकाया' }))
  vi.stubGlobal('fetch', fetchMock)
  beginSession({ access_token: 'mock', expires_in: 60 })
  try {
    const user = userEvent.setup()
    render(
      <MemoryRouter>
        <VoicePage />
      </MemoryRouter>,
    )
    await user.type(screen.getByRole('textbox'), 'bakaya kitna hai')
    await user.click(screen.getByRole('button', { name: 'Ask Munshi' }))
    await screen.findByText('बकाया')
    expect(JSON.parse(fetchMock.mock.calls[0][1].body).language).toBe('Hindi')
    await user.click(screen.getByRole('button', { name: 'Read aloud' }))
    expect(speak.mock.calls[0][0]).toMatchObject({ lang: 'hi-IN', text: 'बकाया' })
    cancel.mockClear()
    await user.click(screen.getByRole('button', { name: 'Stop playback' }))
    expect(cancel).toHaveBeenCalledOnce()
  } finally {
    logout()
  }
})
