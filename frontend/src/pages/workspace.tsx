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
      <Button onClick={() => queries.forEach((q) => void q.refetch())}>Retry</Button>
    </div>
  ) : (
    <p role="status">Loading synthetic records…</p>
  )
}
export function Activity({ runs }: { runs: Run[] }) {
  return runs.length ? (
    <div className="activity-feed">
      {runs.map((r) => (
        <div className="activity-row" key={r.id}>
          <span className="activity-dot" />
          <div>
            <strong>{r.name}</strong>
            <p>
              {r.error || r.details.services.join(' · ')}{' '}
              {r.details.approval_required ? ' · Human approval required' : ''}
            </p>
            <small>
              {r.details.task} · {new Date(r.started).toLocaleString()} –{' '}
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
  const run = useMutation({ mutationFn: (key: string) => chat('Review ' + key, undefined, undefined, key) })
  return (
    <Panel title={agent ? 'Agent analysis' : 'Your AI team'}>
      <div className="filter-toolbar">
        {(agent ? [agent] : ['finance', 'recovery', 'reconciliation', 'security', 'growth', 'voice']).map(
          (k) => (
            <Button key={k} variant="secondary" disabled={run.isPending} onClick={() => run.mutate(k)}>
              Run {k}
            </Button>
          ),
        )}
      </div>
      {run.isPending && <p role="status">Running analysis…</p>}
      {run.error && <p role="alert">{run.error.message}</p>}
      {run.data && (
        <div className="voice-response">
          <Status>{run.data.failed ? 'Failed' : run.data.mode}</Status>
          <p>{run.data.answer}</p>
          <Link className="text-link" to="/assistant">
            Open chat history
          </Link>
        </div>
      )}
    </Panel>
  )
}
export function Grid({ labels, rows }: { labels: string[]; rows: ReactNode[][] }) {
  return rows.length ? (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            {labels.map((l) => (
              <th key={l}>{l}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((cell, j) => (
                <td key={j}>{cell}</td>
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
            aria-label={'Search ' + title}
            maxLength={80}
            placeholder={'Search ' + title}
            onChange={(e) => set('search', e.target.value)}
          />
        </label>
        {filters.map(([k, values]) => (
          <select key={k} aria-label={k} className="select-compact" onChange={(e) => set(k, e.target.value)}>
            <option value="">All {k}</option>
            {values.map((v) => (
              <option key={v}>{v}</option>
            ))}
          </select>
        ))}
      </div>
      {q.data ? (
        <>
          <Grid labels={labels} rows={q.data.items.map(row)} />
          <div className="filter-toolbar">
            <Button variant="secondary" disabled={page === 1} onClick={() => setPage(page - 1)}>
              Previous
            </Button>{' '}
            Page {page} · {q.data.total} records{' '}
            <Button
              variant="secondary"
              disabled={page * 15 >= q.data.total}
              onClick={() => setPage(page + 1)}
            >
              Next
            </Button>
          </div>
        </>
      ) : (
        <Loading queries={[q]} />
      )}
    </Panel>
  )
}
