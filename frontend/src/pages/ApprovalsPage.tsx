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
  action_payload: { preview?: string }
}
export function ApprovalsPage() {
  const q = useApi<Page<Approval>>('/approvals?page_size=100')
  const decision = useMutation({
    mutationFn: async ({ id, decision }: { id: string; decision: string }) => {
      await request('/approvals/' + id + '/decision', { decision })
      await cache.invalidateQueries({ predicate: (q) => String(q.queryKey[0]).startsWith('/approvals') })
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
                  <strong>{a.action_type}</strong>
                  <p>{a.action_payload.preview || JSON.stringify(a.action_payload)}</p>
                  <small>{new Date(a.requested_at).toLocaleString()}</small>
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
                        {v === 'approved' ? 'Approve' : 'Reject'}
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
