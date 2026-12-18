export type Recognition = {
  lang: string
  start: () => void
  stop: () => void
  abort: () => void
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
