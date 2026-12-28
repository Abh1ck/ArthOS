import { baseUrl, logout, useSession } from './api'
import type { Language } from '../types'

export type ReplyLanguage = Language | 'Hinglish'
export type SpeechConfig = { configured: boolean; voices: Record<ReplyLanguage, string[]> }
export type SpeechMessage = { executions?: import('./work').Execution[]; id: string; content: string; language: ReplyLanguage; details?: string[] }
export type InputLanguage = Language | 'Auto' | 'Hinglish'

export async function voiceRequest(path: string, signal: AbortSignal, body?: Blob) {
  const { token } = useSession.getState()
  if (!token) throw Error('Sign in again')
  const response = await fetch(baseUrl + '/speech/' + path, {
    method: 'POST', body, headers: { Authorization: 'Bearer ' + token },
    signal: AbortSignal.any([signal, AbortSignal.timeout(38000)]),
  })
  if (useSession.getState().token !== token) throw Error('Session changed')
  if (response.status === 401) logout()
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}))
    throw Error(payload.error?.message || 'Speech unavailable')
  }
  return response
}

const rate = 16000
export function encodeWav(samples: Float32Array) {
  const bytes = new ArrayBuffer(44 + samples.length * 2)
  const view = new DataView(bytes)
  const tag = (offset: number, text: string) =>
    [...text].forEach((char, i) => view.setUint8(offset + i, char.charCodeAt(0)))
  tag(0, 'RIFF')
  view.setUint32(4, bytes.byteLength - 8, true)
  tag(8, 'WAVEfmt ')
  view.setUint32(16, 16, true)
  view.setUint16(20, 1, true)
  view.setUint16(22, 1, true)
  view.setUint32(24, rate, true)
  view.setUint32(28, rate * 2, true)
  view.setUint16(32, 2, true)
  view.setUint16(34, 16, true)
  tag(36, 'data')
  view.setUint32(40, samples.length * 2, true)
  samples.forEach((v, i) => view.setInt16(44 + 2 * i, Math.max(-1, Math.min(v, 1)) * 32767, true))
  return new Blob([bytes], { type: 'audio/wav' })
}

export async function capture(signal: AbortSignal, done: (audio: Blob) => void, chunk?: (pcm: Int16Array) => void) {
  const context = new AudioContext({ sampleRate: rate })
  let stream: MediaStream | undefined
  let stopped = false
  let deadline: number | undefined
  function release() {
    window.clearTimeout(deadline)
    stream?.getTracks().forEach((track) => track.stop())
    if (!stopped) void context.close()
    stopped = true
  }
  signal.addEventListener('abort', release, { once: true })
  try {
    await context.resume()
    await context.audioWorklet.addModule('/voice-capture.js')
    signal.throwIfAborted()
    stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    signal.throwIfAborted()
    const source = context.createMediaStreamSource(stream)
    const processor = new AudioWorkletNode(context, 'voice-capture')
    const samples = new Float32Array(rate * 30)
    let used = 0
    let sent = 0
    function sendBlock() {
      if (chunk && sent < used) {
        const pcm = Int16Array.from(samples.subarray(sent, used), (v) => Math.max(-1, Math.min(v, 1)) * 32767)
        chunk(pcm)
        sent = used
      }
    }
    function finish() {
      if (stopped) return
      release()
      sendBlock()
      done(encodeWav(samples.subarray(0, used)))
    }
    processor.port.onmessage = ({ data }: MessageEvent<Float32Array>) => {
      if (stopped) return
      const block = data.subarray(0, samples.length - used)
      samples.set(block, used)
      used += block.length
      if (used - sent >= 1600) sendBlock()
      if (used === samples.length) finish()
    }
    deadline = window.setTimeout(finish, 30000)
    source.connect(processor).connect(context.destination)
    return finish
  } catch (error) {
    release()
    throw error
  }
}
