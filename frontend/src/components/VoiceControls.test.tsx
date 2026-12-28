// @vitest-environment jsdom
import { afterEach, expect, it, vi } from 'vitest'
import { render, screen, cleanup, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { VoiceControls } from './VoiceControls'
import { capture, encodeWav, voiceRequest } from '../services/sarvam'

vi.mock('../services/api', () => ({
  useApi: () => ({ data: { configured: true, voices: { Hindi: ['kavya_hi_conversational', 'shubh_enhi_ads'] } } }),
}))
vi.mock('../services/sarvam', async (original) => ({
  ...(await original<typeof import('../services/sarvam')>()),
  capture: vi.fn(),
  voiceRequest: vi.fn(),
}))

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
  vi.clearAllMocks()
})
function start() {
  const onText = vi.fn()
  const user = userEvent.setup()
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  render(<VoiceControls answer={{ id: 'answer', language: 'Hindi', content: 'नकदी' }}
    language="English" disabled={false} onText={onText} onBusy={vi.fn()} />)
  return { onText, press: (name: string) => user.click(screen.getByRole('button', { name })) }
}

it('requires consent, cancels recording and never uploads cancelled audio', async () => {
  const { press } = start()
  vi.mocked(window.confirm).mockReturnValueOnce(false)
  await press('Request microphone access')
  expect(capture).not.toHaveBeenCalled()
  vi.mocked(capture).mockResolvedValue(() => {})
  await press('Request microphone access')
  await press('Cancel')
  expect(vi.mocked(capture).mock.calls[0][0].aborted).toBe(true)
  expect(voiceRequest).not.toHaveBeenCalled()
})

it('meters captured PCM and clears bars on cancellation', async () => {
  const { press } = start()
  vi.mocked(capture).mockImplementation(async (_, __, chunk) => {
    chunk?.(new Int16Array(1600).fill(4096))
    return () => {}
  })
  await press('Request microphone access')
  expect(document.querySelectorAll('.voice-wave i')).toHaveLength(16)
  expect(document.querySelector<HTMLElement>('.voice-wave i')?.style.transform).toBe('scaleY(0.55)')
  await press('Cancel')
  expect(document.querySelector('.voice-wave')).toBeNull()
})

it('returns an editable transcript without submitting a chat', async () => {
  const { press, onText } = start()
  vi.mocked(capture).mockImplementation(async (_, done) => () => done(encodeWav(new Float32Array(100))))
  vi.mocked(voiceRequest).mockResolvedValue(Response.json({ transcript: 'नकदी', language: 'Hindi' }))
  await press('Request microphone access')
  await press('Stop recording')
  await waitFor(() => expect(onText).toHaveBeenCalledWith('नकदी', 'Hindi'))
  expect(voiceRequest).toHaveBeenCalledOnce()
  expect(vi.mocked(voiceRequest).mock.calls[0][2]?.size).toBe(244)
})

it('matches the response language and replays cached audio without another charge', async () => {
  const { press } = start()
  const play = vi.fn().mockResolvedValue(undefined)
  const pause = vi.fn()
  vi.stubGlobal('Audio', class { play = play; pause = pause })
  vi.stubGlobal('URL', { createObjectURL: () => 'blob:sample', revokeObjectURL: vi.fn() })
  vi.mocked(voiceRequest).mockResolvedValue(new Response('audio'))
  await press('Read aloud')
  expect(vi.mocked(voiceRequest).mock.calls[0][0]).toContain('speaker=kavya_hi_conversational')
  await press('Pause')
  await press('Resume')
  await press('Stop playback')
  await press('Read aloud')
  expect(play).toHaveBeenCalledTimes(3)
  expect(voiceRequest).toHaveBeenCalledOnce()
})

it('offers browser fallback after provider quota failure', async () => {
  const { press } = start()
  vi.mocked(voiceRequest).mockRejectedValue(Error('Speech quota unavailable'))
  await press('Read aloud')
  expect(await screen.findByText('Speech quota unavailable')).toBeTruthy()
  expect((screen.getByLabelText('Speech provider') as HTMLSelectElement).value).toBe('Browser')
})

it('only speaks new replies after opt-in and permits immediate interruption', async () => {
  const user = userEvent.setup()
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  const play = vi.fn().mockResolvedValue(undefined)
  const pause = vi.fn()
  vi.stubGlobal('Audio', class { play = play; pause = pause })
  vi.stubGlobal('URL', { createObjectURL: () => 'blob:sample', revokeObjectURL: vi.fn() })
  vi.mocked(voiceRequest).mockResolvedValue(new Response('audio'))
  const props = { onText: vi.fn(), onBusy: vi.fn(), language: 'Hindi' as const, disabled: false }
  const answer = { id: 'old', content: 'नकदी', language: 'Hindi' as const }
  const view = render(<VoiceControls {...props} answer={answer} autoId="old" />)
  await user.click(screen.getByLabelText('Voice settings'))
  await user.click(screen.getByLabelText('Voice conversation'))
  expect(play).not.toHaveBeenCalled()
  view.rerender(<VoiceControls {...props} answer={{...answer, id:'new'}} autoId="new" />)
  await waitFor(() => expect(play).toHaveBeenCalledOnce())
  await user.click(screen.getByLabelText('Stop playback'))
  expect(pause).toHaveBeenCalledOnce()
  expect(voiceRequest).toHaveBeenCalledOnce()
})

it('restores the original draft when recording is cancelled', async () => {
  const user = userEvent.setup()
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  vi.mocked(capture).mockResolvedValue(() => {})
  const onText = vi.fn()
  render(<VoiceControls language="English" draft="keep me" onBusy={vi.fn()} onText={onText} disabled={false} />)
  await user.click(screen.getByLabelText('Request microphone access'))
  await user.click(screen.getByLabelText('Cancel'))
  expect(onText).toHaveBeenCalledWith('keep me')
  expect(voiceRequest).not.toHaveBeenCalled()
})
