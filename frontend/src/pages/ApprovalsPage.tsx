import { t, locales, useLocale } from '../i18n'
import { useMutation } from '@tanstack/react-query'
import { Button, Panel, Status, EmptyState } from '../components/ui'
import { cache, request, useApi, type Page } from '../services/api'
import { PageHeader } from './shared'
import { Loading } from './workspace'
type Approval = {
  id: string
  action_type: string
  status: string
  requested_at: string
  action_payload: {
    preview?: string
    number?: string
    when?: string
    channel?: string
    interval_days?: number
    limit?: number
  }
}
export function ApprovalsPage() {
  const locale = locales[useLocale((s) => s.language)]
  const format = (value: string) =>
    new Date(value).toLocaleString(locale, { timeZone: 'Asia/Kolkata' }) + ' IST'
  const q = useApi<Page<Approval>>('/approvals?page_size=100')
  const decision = useMutation({
    mutationFn: async ({ id, decision }: { id: string; decision: string }) => {
      await request('/approvals/' + id + '/decision', { decision })
      await cache.invalidateQueries({
        predicate: (q) => /^\/(approvals|reminders)/.test(String(q.queryKey[0])),
      })
    },
  })
  if (!q.data) return <Loading queries={[q]} />
  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="APPROVAL CENTER"
        title="You’re in control."
        subtitle="Only owners and admins can decide. Approval never sends a reminder or executes a payment."
      />
      {decision.error && <p role="alert">{decision.error.message}</p>}
      {[true, false].map((pending) => {
        const items = q.data.items.filter((a) => (a.status === 'pending') === pending)
        return (
          <Panel key={String(pending)} title={pending ? 'Pending review' : 'Decision history'}>
            {!items.length && (
              <EmptyState title="No requests" detail="Draft a reminder in Payment Recovery." />
            )}
            {items.map((a) => (
              <div className="activity-row decision-row" key={a.id}>
                <div>
                  <strong>{t(a.action_type)}</strong>
                  <p>{a.action_payload.preview || JSON.stringify(a.action_payload)}</p>
                  {a.action_payload.when && (
                    <p>
                      {a.action_payload.number} · {t(a.action_payload.channel || '')} ·{' '}
                      {format(a.action_payload.when)} · {a.action_payload.interval_days}d ×{' '}
                      {a.action_payload.limit}
                    </p>
                  )}
                  <small>{format(a.requested_at)}</small>
                </div>
                <Status>{a.status}</Status>
                {pending && (
                  <div className="heading-actions">
                    {['approved', 'rejected'].map((v) => (
                      <Button
                        key={v}
                        disabled={decision.isPending}
                        variant={v === 'approved' ? 'primary' : 'secondary'}
                        onClick={() => decision.mutate({ id: a.id, decision: v })}
                      >
                        {v === 'approved' ? t('Approve') : t('Reject')}
                      </Button>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </Panel>
        )
      })}
    </div>
  )
}
