import { toast } from 'sonner'
import { Clock3 } from 'lucide-react'
import { Button, EmptyState, Panel, Status } from '../components/ui'
import { useDemoStore } from '../store/useDemoStore'
import { formatINR } from '../lib/finance'
import { PageHeader } from './shared'

export function ApprovalsPage() {
  const approvals = useDemoStore((state) => state.data.approvals)
  const updateApproval = useDemoStore((state) => state.updateApproval)
  const pending = approvals.filter((item) => item.status === 'Pending')
  const history = approvals.filter((item) => item.status !== 'Pending')
  const decide = (id: string, status: 'Approved' | 'Rejected') => {
    updateApproval(id, status)
    toast.success(`Action ${status.toLowerCase()} locally; no external action was taken`)
  }
  return <div className="page-stack">
    <PageHeader eyebrow="APPROVAL CENTER" title="You’re in control." subtitle="Review suggested actions before anything moves forward." />
    <div className="synthetic-note"><span className="online-dot" /> Approvals only change local demo state. Nothing is sent or executed.</div>
    <div className="approval-summary"><div><span>Awaiting your review</span><strong>{pending.length}</strong></div><div><span>Approved in this demo</span><strong>{history.filter((item) => item.status === 'Approved').length}</strong></div><div><span>Rejected in this demo</span><strong>{history.filter((item) => item.status === 'Rejected').length}</strong></div></div>
    <Panel title="Pending actions">{pending.length ? <div className="approval-list">{pending.map((item) => <article className="approval-card" key={item.id}><div className="approval-symbol"><Clock3 size={17} /></div><div className="approval-main"><div className="approval-title"><strong>{item.title}</strong><Status>Pending</Status></div><p>{item.description}</p><small>{item.createdAt}{item.amount ? ` · ${formatINR(item.amount)}` : ''}</small><div className="approval-disclaimer">Local preview only. This will not contact a customer, move funds, or change provider records.</div></div><div className="approval-actions"><Button variant="secondary" onClick={() => decide(item.id, 'Rejected')}>Reject</Button><Button onClick={() => decide(item.id, 'Approved')}>Approve locally</Button></div></article>)}</div> : <EmptyState title="You’re all caught up" detail="New suggested actions will appear here for your review." />}</Panel>
    <Panel title="Action history">{history.length ? <div className="activity-feed">{history.map((item) => <div className="activity-row" key={item.id}><span className={`activity-dot ${item.status === 'Approved' ? 'dot-approved' : 'dot-rejected'}`} /><div><strong>{item.title}</strong><p>{item.description}</p></div><small>{item.createdAt}</small><Status>{item.status}</Status></div>)}</div> : <EmptyState title="No completed decisions yet" detail="Approved and rejected demo actions will be listed here." />}</Panel>
  </div>
}
