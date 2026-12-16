import { t } from '../i18n'
import { useMutation } from '@tanstack/react-query'
import { Button, Metric, Panel } from '../components/ui'
import { request, useApi, money } from '../services/api'
import { PageHeader } from './shared'
import { AgentPanel, Grid, Loading } from './workspace'
type Issue = {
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
  claim: { reference: string; amount_paise: number; claimed_status: string; claimed_date: string }
  existing_receipts: string[]
  candidates: { transaction_id: string; status: string; amount_paise: number }[]
  allocations: { invoice_id: string; amount_paise: number }[]
  settlements: { id: string; status: string; amount_paise: number }[]
}
export function Findings({ result: r }: { result: Evidence }) {
  return (
    <div className="voice-response">
      <strong>
        {r.claim.reference} · {r.outcome.replaceAll('_', ' ')}
      </strong>
      <p>
        {t('Claim')} {money(r.claim.amount_paise)} {r.claim.claimed_date} {r.claim.claimed_status} ·{' '}
        {r.existing_receipts.length} {t('stored receipt(s) with this reference. Check for reuse.')}
      </p>
      {r.candidates.map((tx) => (
        <p key={tx.transaction_id}>
          {t('Ledger')} {money(tx.amount_paise)} · {t(tx.status)} · {tx.transaction_id}
        </p>
      ))}
      {r.allocations.map((a) => (
        <p key={a.invoice_id}>
          {t('Invoice')} {a.invoice_id} · {money(a.amount_paise)}
        </p>
      ))}
      {r.settlements.length ? (
        r.settlements.map((s) => (
          <p key={s.id}>
            {t('Settlement')} {s.id} · {s.status} · {money(s.amount_paise)}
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
      {check.error && <p role="alert">{check.error.message}</p>}
      {check.data && (
        <Panel title="Settlement evidence">
          <Findings result={check.data} />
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
                disabled={!r.provider_reference || check.isPending}
                onClick={() => check.mutate(r)}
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
