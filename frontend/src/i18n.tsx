import { create } from 'zustand'
import type { Language } from './types'
import { phrases } from './phrases'
export const locales = { English: 'en-IN', Hindi: 'hi-IN', Kannada: 'kn-IN' }
export const languages = Object.keys(locales) as Language[]
const saved = localStorage.getItem('arthos-language') as Language
export const useLocale = create(() => ({
  language: languages.includes(saved) ? saved : ('English' as Language),
}))
export function prefer(language: Language) {
  if (!languages.includes(language)) return
  localStorage.setItem('arthos-language', language)
  document.documentElement.lang = locales[language].slice(0, 2)
  useLocale.setState({ language })
}
export function t(key: string) {
  const { language } = useLocale.getState()
  if (language === 'English') return key
  const label = key.replaceAll('_', ' ').toLowerCase()
  const pair =
    phrases[key] ??
    phrases[label] ??
    phrases[label.replace(/(^| )\w/g, (x) => x.toUpperCase())] ??
    phrases[label.charAt(0).toUpperCase() + label.slice(1)]
  return pair?.[language === 'Hindi' ? 0 : 1] ?? key
}
