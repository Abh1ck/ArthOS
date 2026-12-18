// @vitest-environment jsdom
import { expect, it } from 'vitest'
import { detect } from './munshi'
import { transcriptBuffer } from './liveSpeech'

it('replaces interim words, preserves earlier finals and ignores duplicate or late fragments', () => {
  const add = transcriptBuffer()
  const first = { index: 0, event: 'transcript.partial' as const, text: 'ನನ್ನ' }
  expect(add(first)).toBe('ನನ್ನ')
  expect(add({ ...first, text: 'ನನ್ನ ಬಳಿ' })).toBe('ನನ್ನ ಬಳಿ')
  const final = { index: 0, event: 'transcript.final' as const, text: 'ನನ್ನ ಬಳಿ ಎಷ್ಟು' }
  expect(add(final)).toBe(final.text)
  expect(add(final)).toBe(final.text)
  expect(add({ ...first, index: 1, text: 'ನಗದು' })).toBe('ನನ್ನ ಬಳಿ ಎಷ್ಟು ನಗದು')
  expect(add(first)).toBe('ನನ್ನ ಬಳಿ ಎಷ್ಟು ನಗದು')
  expect(add({ ...final, index: 1, text: 'ನಗದು ಇದೆ?' })).toBe('ನನ್ನ ಬಳಿ ಎಷ್ಟು ನಗದು ಇದೆ?')
})

it('ignores the account language when there is a clear conversational signal', () => {
  expect(detect('ನನ್ನ ಬಳಿ ಎಷ್ಟು ನಗದು ಇದೆ?', 'English')).toBe('Kannada')
  expect(detect('Nanna bali eshtu nagadu ide?', 'English')).toBe('Kannada')
  expect(detect('मेरा कैश बैलेंस कितना है?', 'English')).toBe('Hindi')
  expect(detect('Mera cash balance kitna hai?', 'Kannada')).toBe('Hinglish')
  expect(detect('What is my current cash balance?', 'Hindi')).toBe('English')
})
