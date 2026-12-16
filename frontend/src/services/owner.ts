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
export async function authenticate(path: string, data: unknown) {
  const response = await fetch(baseUrl + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  const payload = await response.json()
  if (!response.ok) throw Error(payload.error?.message || 'Please check the details and retry')
  beginSession(payload as Token)
}
import { baseUrl } from './api'
