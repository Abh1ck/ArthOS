import { ExecutionLine, Working } from '../components/Team'
import { Mark } from '../components/Marks'
import { specialists } from '../specialists'
import { t, useLocale } from '../i18n'
import { chooseThread } from '../services/munshi'
import { useState, type ReactNode } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Button, EmptyState, Status, Panel } from '../components/ui'
import { chat, useApi, type Page, type Run } from '../services/api'

export type LedgerRow = {
  id: string
  direction: string
  provider_reference: string | null
  description: string
  status: string
  method: string
  amount_paise: number
  occurred_at: string
}
type Query = { error: Error | null; refetch: () => unknown }
export function Loading({ queries }: { queries: Query[] }) {
  const error = queries.find((q) => q.error)?.error
  return error ? (
    <div className="security-warning" role="alert">
      {error.message}
      <Button onClick={() => queries.forEach((q) => void q.refetch())}>{t('Retry')}</Button>
    </div>
  ) : (
    <p role="status">{t('Loading…')}</p>
  )
}
export function Activity({ runs }: { runs: Run[] }) {
  return runs.length ? (
    <div className="activity-feed">
      {runs.map((r) => (
        <div className="activity-row" key={r.id}>
          <Mark index={specialists.findIndex(([, name]) => name === r.name)} size={32} />
          <div>
            <strong>{t(r.name)}</strong>
            <p>
              {r.error || r.details.services.join(' · ')}{' '}
              {r.details.approval_required ? ' · Human approval required' : ''}
            </p>
            <small>
              {t(r.details.task)} · {new Date(r.started).toLocaleString()} –{' '}
              {new Date(r.completed).toLocaleTimeString()}
            </small>
          </div>
          <Status>{r.status}</Status>
        </div>
      ))}
    </div>
  ) : (
    <EmptyState title="No runs yet" detail="Ask the assistant or run an agent." />
  )
}
export function AgentPanel({ agent }: { agent?: string }) {
  const { language } = useLocale()
  const run = useMutation({
    mutationFn: (key: string) => chat(t('Review') + ' ' + t(key), language, undefined, key),
    onSuccess: (reply) => chooseThread(reply.conversation_id),
  })
  return (
    <Panel title={agent ? 'Agent analysis' : 'Your AI team'}>
      <div className="filter-toolbar">
        {(agent ? [agent] : ['finance', 'recovery', 'reconciliation', 'security', 'growth', 'voice']).map(
          (k) => (
            <Button key={k} variant="secondary" disabled={run.isPending} onClick={() => run.mutate(k)}>
              <Mark index={specialists.findIndex(([slug]) => slug === k)} size={24}/>
              {t('Run')} {t(k)}
            </Button>
          ),
        )}
      </div>
      {run.isPending && <><p role="status">{t('Running analysis…')}</p><Working surface="agent" /></>}
      {run.error && <p role="alert">{run.error.message}</p>}
      {run.data && (
        <div className="voice-response">
          <Status>{run.data.failed ? 'Failed' : run.data.mode}</Status>
          <p>{run.data.answer}</p>
          <ExecutionLine runs={run.data.executions}/>
          <Link className="text-link" to="/assistant">
            {t('Open chat history')}
          </Link>
        </div>
      )}
    </Panel>
  )
}
export function Grid({ labels, rows }: { labels: string[]; rows: ReactNode[][] }) {
  return rows.length ? (
    <div className="table-scroll" role="region" tabIndex={0} aria-label={labels.map(t).join(', ')}>
      <table>
        <thead>
          <tr>
            {labels.map((l) => (
              <th key={l}>{t(l)}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((cell, j) => (
                <td key={j}>
                  {typeof cell === 'string' &&
                  /^(Status|Method|Direction|Language|Action|Evidence|Comparison|Reuse)$/.test(labels[j])
                    ? t(cell)
                    : cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <EmptyState title="No matching records" detail="Check the current search and filters." />
  )
}
export function Records<T>({
  path,
  title,
  labels,
  row,
  filters = [],
}: {
  path: string
  title: string
  labels: string[]
  row: (item: T) => ReactNode[]
  filters?: [string, string[]][]
}) {
  const [page, setPage] = useState(1)
  const [params, setParams] = useState<Record<string, string>>({})
  function set(k: string, v: string) {
    setPage(1)
    const next = { ...params }
    if (v) next[k] = v
    else delete next[k]
    setParams(next)
  }
  const q = useApi<Page<T>>(
    path +
      '?' +
      new URLSearchParams({
        ...(path === '/invoices' ? { as_of: '2026-12-13' } : {}),
        ...params,
        page: String(page),
        page_size: '15',
      }),
  )
  return (
    <Panel title={title}>
      <div className="filter-toolbar">
        <label className="search-field">
          <input
            aria-label={t('Search') + ' ' + t(title)}
            maxLength={80}
            placeholder={t('Search') + ' ' + t(title)}
            onChange={(e) => set('search', e.target.value)}
          />
        </label>
        {filters.map(([k, values]) => (
          <select key={k} aria-label={k} className="select-compact" onChange={(e) => set(k, e.target.value)}>
            <option value="">
              {t('All')} {t(k)}
            </option>
            {values.map((v) => (
              <option key={v} value={v}>
                {t(v)}
              </option>
            ))}
          </select>
        ))}
      </div>
      {q.data ? (
        <>
          <Grid labels={labels} rows={q.data.items.map(row)} />
          <div className="filter-toolbar">
            <Button variant="secondary" disabled={page === 1} onClick={() => setPage(page - 1)}>
              {t('Previous')}
            </Button>{' '}
            {t('Page')} {page} · {q.data.total} {t('records')}{' '}
            <Button
              variant="secondary"
              disabled={page * 15 >= q.data.total}
              onClick={() => setPage(page + 1)}
            >
              {t('Next')}
            </Button>
          </div>
        </>
      ) : (
        <Loading queries={[q]} />
      )}
    </Panel>
  )
}
