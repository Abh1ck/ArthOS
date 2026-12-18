import { baseUrl, useSession } from './api'
import type { InputLanguage, ReplyLanguage } from './sarvam'

export type Segment = {
  event: 'transcript.partial' | 'transcript.final'
  index: number
  text: string
  language?: ReplyLanguage
}

export function transcriptBuffer() {
  const parts = new Map<number, Segment>()
  return (part: Segment) => {
    if (parts.get(part.index)?.event !== 'transcript.final') parts.set(part.index, part)
    return [...parts.values()].sort((a, b) => a.index - b.index)
      .map((row) => row.text.trim()).filter(Boolean).join(' ').slice(0, 2000)
  }
}

export function streamSpeech(signal: AbortSignal, language: InputLanguage,
  update: (text: string, language?: ReplyLanguage) => void, fallback: () => void) {
  if (typeof AudioWorkletNode === 'undefined') return
  const token = useSession.getState().token
  if (!token || !window.WebSocket) return
  const url = new URL(baseUrl + '/speech/live', location.origin)
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
  if (url.protocol !== 'wss:' && !['localhost','127.0.0.1'].includes(url.hostname)) return
  const ws = new WebSocket(url)
  const merge = transcriptBuffer()
  let ready = false
  let closed = false
  let stopped = false
  let finalText = ''
  const openSegments = new Set<number>()
  let detected: ReplyLanguage | undefined
  const pending: Int16Array[] = []
  let resolve!: (ok: boolean) => void
  const drained = new Promise<boolean>((done) => { resolve = done })
  let timer = window.setTimeout(() => close(false), 12000)
  function close(ok: boolean) {
    if (closed) return
    closed = true
    window.clearTimeout(timer)
    pending.length = 0
    if (!ok && !signal.aborted) fallback()
    ws.close()
    resolve(ok)
  }
  signal.addEventListener('abort', () => close(false), { once: true })
  ws.onopen = () => {
    if (signal.aborted || useSession.getState().token !== token) return close(false)
    ws.send(JSON.stringify({ token, language, consent: true }))
  }
  ws.onclose = ws.onerror = () => close(false)
  ws.onmessage = ({ data }) => {
    if (closed || signal.aborted) return
    const event = JSON.parse(data)
    if (event.event === 'ready') {
      ready = true
      if (!stopped) window.clearTimeout(timer)
      pending.splice(0).forEach(send)
      if (stopped && !closed) ws.send('stop')
    } else if (event.event === 'done') {
      if (finalText) update(finalText, detected)
      close(!!finalText && !openSegments.size)
    } else if (event.event === 'transcript.partial' || event.event === 'transcript.final') {
      const text = merge(event)
      detected = language === 'Auto' ? event.language : language
      if (event.event === 'transcript.final') {
        openSegments.delete(event.index)
        finalText = text
      } else openSegments.add(event.index)
      update(text, detected)
    }
  }
  function send(pcm: Int16Array) {
    if (closed) return
    if (!ready) pending.push(pcm)
    else if (ws.readyState === WebSocket.OPEN && ws.bufferedAmount < 320000) ws.send(pcm.buffer as ArrayBuffer)
    else close(false)
  }
  return {
    send,
    async finish() {
      if (closed) return drained
      stopped = true
      window.clearTimeout(timer)
      timer = window.setTimeout(() => close(false), 9000)
      if (ready && ws.readyState === WebSocket.OPEN) ws.send('stop')
      return drained
    },
  }
}
