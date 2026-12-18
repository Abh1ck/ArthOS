import { create } from 'zustand'
import type { Language } from '../types'
export const thread = create(() => ({ id: undefined as string | undefined }))
export const chooseThread = (id?: string) => thread.setState({ id })
export const openPayment = (search = '', query = '') =>
  window.dispatchEvent(new CustomEvent('payment', { detail: { search, query } }))
export function command(query: string) {
  if (
    /unpaid|find customer|record payment|update kar|pay kiye|payment mila|भुगतान दर्ज|पैसे दिए|ಪಾವತಿ ದಾಖಲಿಸಿ|ಹಣ ಕೊಟ್ಟ/i.test(
      query,
    )
  ) {
    openPayment(query.match(/^(.+?)\s+ne\s/i)?.[1] || query.match(/find customer\s+(.+)$/i)?.[1] || '', query)
    return true
  }
  if (
    /draft (?:a |an )?(?:payment )?reminder|prepare (?:a )?(?:customer )?(?:payment )?reminder|schedule reminder|send reminder|अनुस्मारक|ಜ್ಞಾಪನೆ/i.test(
      query,
    )
  ) {
    window.dispatchEvent(new Event('reminder'))
    return true
  }
  if (/profile|प्रोफ़ाइल|ಪ್ರೊಫೈಲ್|change language|switch language|bhasha|भाषा|ಭಾಷೆ/i.test(query)) {
    window.dispatchEvent(new CustomEvent('preference', { detail: query }))
    return true
  }
  return false
}
export function detect(text: string, preferred: Language): Language | 'Hinglish' {
  if (/\b(nanna|eshtu|nagadu|beku)\b/i.test(text)) return 'Kannada'
  if (/\b(cash|balance|business|customer|sales|profit|payment)\b/i.test(text)
    && /[ऀ-ॿ]|\b(mera|kitna|kitni|hai|mere|mujhe|kya|batao)\b/i.test(text)) return 'Hinglish'
  if (/[ಀ-೿]/.test(text)) return 'Kannada'
  if (/[ऀ-ॿ]|\b(kitna|baki|karo|paise|paanch|bakaya|mera|hai|karunga|kiye|mila)\b/i.test(text)) return 'Hindi'
  if (/[a-z]/i.test(text)) return 'English'
  return preferred
}
