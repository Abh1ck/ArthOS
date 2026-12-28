import { expect, it, vi } from 'vitest'
import { envelope, meterPlayback } from './wave'

it('maps actual PCM energy including silence, polarity and clipping', () => {
  expect(envelope(new Int16Array([0, -4096, 4096, 32767]), 4)).toEqual([0,.5,.5,1])
  expect(envelope(new Float32Array([0, -.125, .125, 1]), 4)).toEqual([0,.5,.5,1])
  expect(envelope(new Int16Array(0))).toEqual(Array(16).fill(0))
})

it('meters decoded playback at its current position and releases the meter on abort', async () => {
  vi.useFakeTimers()
  const signal = new AbortController()
  try {
    vi.stubGlobal('window', globalThis)
    const channel = new Float32Array(3200)
    channel.fill(.125, 1600)
    vi.stubGlobal('OfflineAudioContext', class {
      async decodeAudioData() {
        return { sampleRate: 16000, getChannelData: () => channel }
      }
    })
    const playback = { currentTime: .1, paused: false }
    const render = vi.fn()
    await meterPlayback(new Blob(), playback as HTMLAudioElement, signal.signal, render)
    vi.advanceTimersByTime(80)
    expect(render).toHaveBeenLastCalledWith(Array(16).fill(0))
    playback.currentTime = .2
    vi.advanceTimersByTime(80)
    expect(render).toHaveBeenLastCalledWith(Array(16).fill(.5))
    playback.paused = true
    vi.advanceTimersByTime(160)
    signal.abort()
    playback.paused = false
    vi.advanceTimersByTime(160)
    expect(render).toHaveBeenCalledTimes(2)
  } finally {
    signal.abort()
    vi.useRealTimers()
    vi.unstubAllGlobals()
  }
})
