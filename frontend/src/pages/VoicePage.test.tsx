// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { VoicePage } from './VoicePage'

const mediaDevicesDescriptor = Object.getOwnPropertyDescriptor(navigator, 'mediaDevices')

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  if (mediaDevicesDescriptor) Object.defineProperty(navigator, 'mediaDevices', mediaDevicesDescriptor)
  else Reflect.deleteProperty(navigator, 'mediaDevices')
})

describe('voice assistant local microphone states', () => {
  it('surfaces a denied microphone permission without claiming a recording started', async () => {
    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: { getUserMedia: vi.fn().mockRejectedValue(new DOMException('Denied', 'NotAllowedError')) },
    })
    vi.stubGlobal('MediaRecorder', class {})
    render(<VoicePage />)

    await userEvent.setup().click(screen.getAllByRole('button', { name: 'Request microphone access' })[0])

    expect(await screen.findByText('Microphone permission was denied.')).toBeTruthy()
    expect(screen.getByText(/Allow access in your browser settings to record locally/)).toBeTruthy()
    expect(screen.queryByText('Recording locally in this browser. Nothing is uploaded.')).toBeNull()
  })
})
