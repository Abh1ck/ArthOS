import { t } from '../i18n'
import { useMutation } from '@tanstack/react-query'
import { Button, Metric, Panel } from '../components/ui'
import { cache, request, useApi, money } from '../services/api'
import { PageHeader } from './shared'
import { AgentPanel, Grid, Loading } from './workspace'
type Issue = {
  record_id: string
  provider_reference: string
  status: string
  transaction_amount_paise: number
  settlement_amount_paise: number | null
  difference_paise: number | null
  notes: string
  transaction_id: string
}
export type Evidence = {
  outcome: string
  claim: {
    reference: string | null
    amount_paise: number | null
    claimed_status: string | null
    claimed_date: string | null
    sender?: string | null
    recipient?: string | null
  }
  missing?: string[]
  existing_receipts: string[]
  candidates: { transaction_id: string; status: string; amount_paise: number }[]
  allocations: { transaction_id: string; invoice_number: string; invoice_id: string; amount_paise: number }[]
  settlements: { item_id: string; transaction_id: string; id: string; status: string; amount_paise: number }[]
}
export function Findings({ result: r }: { result: Evidence }) {
  const fields: Record<string, string> = {
    reference: 'Reference', amount_paise: 'Amount ₹', claimed_date: 'Date',
    claimed_status: 'Claimed status', sender: 'Sender', recipient: 'Recipient',
  }
  return (
    <div className="voice-response">
      <strong>
        {r.claim.reference} · {t(r.outcome.replaceAll('_', ' '))}
      </strong>
      <p>
        {t('Claim')} {r.claim.amount_paise == null ? '—' : money(r.claim.amount_paise)}{' '}
        {r.claim.claimed_date} {r.claim.claimed_status}
      </p>
      {r.claim.sender && <p>{t('Sender')} · {r.claim.sender}</p>}
      {r.claim.recipient && <p>{t('Recipient')} · {r.claim.recipient}</p>}
      {!!r.missing?.length && (
        <p>{t('Missing or unclear')} · {r.missing.map((field) => t(fields[field])).join(', ')}</p>
      )}
      {r.outcome !== 'incomplete' && (
        <p>{r.existing_receipts.length} {t('stored receipt(s) with this reference. Check for reuse.')}</p>
      )}
      {r.candidates.map((tx) => (
        <p key={tx.transaction_id}>
          {t('Ledger')} {money(tx.amount_paise)} · {t(tx.status)} · {tx.transaction_id}
        </p>
      ))}
      {r.allocations.map((a) => (
        <p key={a.transaction_id + a.invoice_id}>
          {t('Invoice')} {a.invoice_number} · {money(a.amount_paise)}
        </p>
      ))}
      {r.outcome === 'incomplete' ? (
        <p>{t('Enter the claim manually.')}</p>
      ) : r.settlements.length ? (
        r.settlements.map((s) => (
          <p key={s.item_id}>
            {t('Settlement')} {s.id} · {t(s.status)} · {money(s.amount_paise)}
          </p>
        ))
      ) : (
        <p>{t('No settlement evidence for this reference.')}</p>
      )}
      <p>{t('Demo ledger only. Never release goods on a screenshot alone.')}</p>
    </div>
  )
}
export function ReconciliationPage() {
  const q = useApi<{
    matched_count: number
    unmatched_count: number
    exception_count: number
    discrepancy_paise: number
    exceptions: Issue[]
  }>('/reconciliation')
  const check = useMutation({
    mutationFn: (r: Issue) =>
      request<Evidence>('/payments/lookup', {
        reference: r.provider_reference,
        amount_paise: r.settlement_amount_paise,
      }),
  })
  const review = useMutation({
    mutationFn: async ({ issue, item, notes }: { issue: Issue; item?: string; notes: string }) => {
      await request('/reconciliation/' + issue.record_id + '/review', {
        decision: item ? 'matched' : 'ignored',
        settlement_item_id: item,
        notes,
      })
    },
    onSuccess: async () => {
      check.reset()
      await cache.invalidateQueries()
    },
  })
  const issue = check.variables
  const match = check.data?.settlements.find(
    (s) => s.transaction_id === issue?.transaction_id && s.amount_paise === issue.transaction_amount_paise,
  )
  if (!q.data) return <Loading queries={[q]} />
  const d = q.data
  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="PAYMENT RECONCILIATION"
        title="Make every payment add up."
        subtitle="Compare synthetic settlements with allocations. Review missing items and delays before resolving any variance."
      />
      <div className="metric-grid">
        <Metric label="Matched" value={String(d.matched_count)} />
        <Metric label="Unmatched" value={String(d.unmatched_count)} />
        <Metric label="Exceptions" value={String(d.exception_count)} />
        <Metric label="Variance" value={money(d.discrepancy_paise)} />
      </div>
      {review.error && <p role="alert">{t(review.error.message)}</p>}
      {review.isSuccess && <p role="status">{t('Saved')}</p>}
      {check.error && <p role="alert">{t(check.error.message)}</p>}
      {check.data && (
        <Panel title="Settlement evidence">
          <Findings result={check.data} />
          {issue && (
            <form
              className="stack pad"
              onSubmit={(e) => {
                e.preventDefault()
                const data = new FormData(e.currentTarget)
                if (!window.confirm(t('Confirm review decision?'))) return
                review.mutate({
                  issue,
                  item: data.get('decision') === 'matched' ? match?.item_id : undefined,
                  notes: String(data.get('notes')).trim(),
                })
              }}
            >
              <label>
                {t('Review')}
                <select name="decision" className="entry" defaultValue="" required>
                  <option value="" disabled>
                    {t('Choose a decision')}
                  </option>
                  {match && <option value="matched">{t('Matched')}</option>}
                  <option value="ignored">{t('Ignore exception')}</option>
                </select>
              </label>
              <label>
                {t('Notes')}
                <input name="notes" className="entry" required pattern=".*\S.*" maxLength={1000} />
              </label>
              <Button disabled={review.isPending}>{t('Save review')}</Button>
            </form>
          )}
        </Panel>
      )}
      <Panel title="Review queue">
        <Grid
          labels={['Reference', 'Ledger', 'Settlement', 'Variance', 'Evidence', 'Action']}
          rows={[...d.exceptions]
            .sort((a, b) => Math.abs(b.difference_paise || 0) - Math.abs(a.difference_paise || 0))
            .map((r) => [
              r.provider_reference || r.transaction_id,
              money(r.transaction_amount_paise),
              money(r.settlement_amount_paise),
              money(r.difference_paise),
              r.notes || r.status,
              <Button
                key="action"
                disabled={!r.provider_reference || check.isPending || review.isPending}
                onClick={() => {
                  review.reset()
                  check.mutate(r)
                }}
              >
                {check.isPending ? t('Checking…') : t('Investigate')}
              </Button>,
            ])}
        />
      </Panel>
      <AgentPanel agent="reconciliation" />
    </div>
  )
}
