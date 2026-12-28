import { useWork, type ChatSurface, type Execution } from './work'
import { QueryClient, useQuery } from '@tanstack/react-query'
import { create } from 'zustand'
import type { Language } from '../types'

export const baseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1').replace(
  /\/$/,
  '',
)
export const cache = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: 30000 } } })
export const useSession = create(() => ({
  token: sessionStorage.getItem('arthos-token'),
  expires: Number(sessionStorage.getItem('arthos-expires')),
}))
function track(id: string, surface: ChatSurface) {
  const session = useSession.getState().token
  let done = false
  let timer: number
  function update(names: string[]) {
    useWork.setState(({ jobs }) => ({ jobs: { ...jobs, [id]: { surface, names } }, result: '' }))
  }
  async function sample() {
    if (done || useSession.getState().token !== session) return
    const names = await request<string[]>('/activity/' + id).catch(() => [])
    if (done || useSession.getState().token !== session) return
    update(names)
    timer = window.setTimeout(sample, 300)
  }
  update([])
  timer = window.setTimeout(sample, 150)
  return (result: string) => {
    done = true
    clearTimeout(timer)
    if (useSession.getState().token !== session) return
    const jobs = { ...useWork.getState().jobs }
    delete jobs[id]
    useWork.setState({ jobs, result })
  }
}
export function logout() {
  const token = useSession.getState().token
  if (token?.startsWith('owner_'))
    void fetch(baseUrl + '/auth/logout', {
      method: 'POST',
      headers: { Authorization: 'Bearer ' + token },
      keepalive: true,
    }).catch(() => {})
  sessionStorage.removeItem('arthos-token')
  sessionStorage.removeItem('arthos-expires')
  useSession.setState({ token: null, expires: 0 })
  cache.clear()
  useWork.setState({ jobs: {}, voice: '', result: '' })
}
export async function request<T>(
  path: string,
  body?: unknown,
  method = body === undefined ? 'GET' : 'POST',
  key?: string,
): Promise<T> {
  const { token, expires } = useSession.getState()
  if (!key && (!token || expires <= Date.now())) {
    logout()
    throw Error('Sign in again')
  }
  const headers: Record<string, string> = key
    ? { 'X-Demo-Login-Key': key }
    : { Authorization: 'Bearer ' + token }
  if (body !== undefined) headers['Content-Type'] = body instanceof File ? body.type : 'application/json'
  const response = await fetch(baseUrl + path, {
    method,
    headers,
    body: body instanceof File ? body : JSON.stringify(body),
    signal: AbortSignal.timeout(60000),
  })
  if (!key && token !== useSession.getState().token) throw Error('Session changed')
  if (!response.ok) {
    if (response.status === 401 && !key) logout()
    const error = await response.json().catch(() => ({}))
    throw Error(
      error.error?.message ||
        error.detail?.message ||
        (typeof error.detail === 'string' ? error.detail : 'Request failed (' + response.status + ')'),
    )
  }
  return path.endsWith('.csv') ? ((await response.blob()) as T) : response.json()
}
export async function login(merchant_id: string, email: string, key: string) {
  const data = await request<{ access_token: string; expires_in: number }>(
    '/auth/demo-login',
    { merchant_id, email },
    'POST',
    key,
  )
  beginSession(data)
}
export type Token = { access_token: string; expires_in: number }
export function beginSession(data: Token) {
  sessionStorage.removeItem('welcome')
  const expires = Date.now() + data.expires_in * 1000
  cache.clear()
  useWork.setState({ jobs: {}, voice: '', result: '' })
  sessionStorage.setItem('arthos-token', data.access_token)
  sessionStorage.setItem('arthos-expires', String(expires))
  useSession.setState({ token: data.access_token, expires })
}
export function useApi<T>(path: string) {
  return useQuery({ queryKey: [path], queryFn: () => request<T>(path) })
}
export type Page<T> = { items: T[]; total: number }
export type Me = {
  merchant: { name: string; owner_name: string; language: string; timezone: string }
  user: { email: string; role: string }
}
export type Summary = Record<
  | 'revenue_paise'
  | 'cash_balance_paise'
  | 'net_operating_profit_paise'
  | 'operating_expenses_paise'
  | 'receivables_paise'
  | 'projected_shortage_paise'
  | 'projected_closing_balance_paise'
  | 'upcoming_obligations_paise'
  | 'expected_receipts_paise'
  | 'potential_recovery_paise'
  | 'cost_of_goods_sold_paise',
  number
>
export type Run = {
  id: string
  name: string
  status: string
  started: string
  completed: string
  error: string | null
  details: { task: string; services: string[]; approval_required: boolean; evidence: unknown }
}
export type Reply = {
  executions?: Execution[]
  message_id?: string
  conversation_id: string
  answer: string
  mode: string
  failed: boolean
  language: Language | 'Hinglish'
  details?: string[]
  results: Record<string, unknown>
}
export const chat = async (
  question: string,
  language?: Language | 'Hinglish',
  conversation_id?: string,
  agent?: string,
  invoice_id?: string,
  page?: string,
  heard?: Language | 'Hinglish',
  surface: ChatSurface = invoice_id ? 'draft' : agent ? 'agent' : 'assistant',
) => {
  const execution_id = globalThis.crypto?.randomUUID?.()
  const finish = execution_id && track(execution_id, surface)
  let result = 'error'
  try {
    const reply = await request<Reply>(agent ? '/agents/' + agent : '/chat', {
      execution_id,
      question,
      language,
      heard,
      conversation_id,
      invoice_id,
      page,
    })
    void cache.invalidateQueries({
      predicate: (q) => /^\/(activity|conversations|approvals)/.test(String(q.queryKey[0])),
    })
    if (!reply.failed) result = 'success'
    return reply
  } finally {
    if (finish) finish(result)
  }
}
export const money = (p: number | null) =>
  p == null ? '—' : new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(p / 100)
