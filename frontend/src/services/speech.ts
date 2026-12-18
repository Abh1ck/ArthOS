export type Recognition = {
  lang: string
  start: () => void
  stop: () => void
  abort: () => void
  interimResults?: boolean
  continuous?: boolean
  onend: () => void
  onresult: (e: { results: { transcript: string; confidence?: number }[][] }) => void
  onerror: (e: { error: string }) => void
}
export type Browser = Window & {
  SpeechRecognition?: new () => Recognition
  webkitSpeechRecognition?: new () => Recognition
}

// Browser-only boundary. Remote implementations must go through an authenticated backend.
export interface SpeechAdapter {
  recognition(): Browser['SpeechRecognition']
  playback(): SpeechSynthesis | undefined
  utterance(text: string): SpeechSynthesisUtterance
}
export const speech: SpeechAdapter = {
  recognition() {
    const browser = window as Browser
    return browser.SpeechRecognition || browser.webkitSpeechRecognition
  },
  playback: () => window.speechSynthesis,
  utterance: (text) => new SpeechSynthesisUtterance(text),
}

// One recording or playback at a time across the page and floating assistant.
let stopActive: (() => void) | undefined
export function stopVoice() {
  stopActive?.()
  speech.playback()?.cancel()
}

export function claimVoice(stop: () => void, signal: AbortSignal) {
  stopVoice()
  stopActive = stop
  signal.addEventListener('abort', () => {
    if (stopActive === stop) stopActive = undefined
  }, { once: true })
}
