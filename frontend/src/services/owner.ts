import { useApi, cache, request, type Token, beginSession } from './api'
import { prefer, t } from '../i18n'
import type { Language } from '../types'
export const empty = {
  name: '',
  shop: '',
  phone: '',
  city: '',
  category: '',
  nature: '',
  address: '',
  gstin: '',
  goal: '',
  notify: true,
  voice: false,
  language: 'English' as Language,
}
export type Details = typeof empty
export type Owner = Details & { avatar?: string; email: string; password_enabled: boolean; demo: boolean }
export const useOwner = () => useApi<Owner>('/profile')
export const fields = {
  name: 'Full name',
  shop: 'Business name',
  phone: 'Phone',
  city: 'City',
  category: 'Business category',
  nature: 'Nature of business',
  address: 'Business address',
  gstin: 'GSTIN (optional)',
  goal: 'Financial goal (optional)',
}
export const details = (p: Owner) =>
  Object.fromEntries(Object.keys(empty).map((k) => [k, p[k as keyof Details]])) as Details
export async function saveProfile(data: Details) {
  const p = await request<Owner>('/profile', data, 'PATCH')
  cache.setQueryData(['/profile'], p)
  prefer(p.language)
  await cache.invalidateQueries({ predicate: (q) => /^\/(me|analysis)/.test(String(q.queryKey[0])) })
  return p
}
export const problem = (e: unknown) =>
  e instanceof Error ? t(e.message) : t('Please check the details and retry')
export type GoogleLink = { link_ticket: string; email: string }
const invalidField: Record<string, string> = {
  email: 'Enter a valid email address.',
  password: 'Use 10 to 128 characters for your password.',
  phone: 'Enter 7 to 15 phone digits.',
  name: 'Enter your full name, up to 160 characters.',
  shop: 'Enter a business name, up to 160 characters.',
  gstin: 'Enter a 15-character GSTIN or leave it blank.',
  language: 'Choose English, Hindi or Kannada.',
}
export async function authResponse(path: string, data: unknown) {
  const response = await fetch(baseUrl + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  const payload = await response.json()
  if (!response.ok) {
    const field = payload.error?.details?.[0]?.location?.at(-1)
    if (response.status === 422 && field && !path.includes('google')) {
      throw Error(invalidField[field] || 'Check your business details and field lengths.')
    }
    throw Error(payload.error?.message || 'Please check the details and retry')
  }
  return payload
}
export async function authenticate(path: string, data: unknown) {
  const payload = await authResponse(path, data)
  if (!payload.access_token || !payload.expires_in) throw Error('Invalid sign-in attempt')
  beginSession(payload as Token)
}
import { baseUrl } from './api'
