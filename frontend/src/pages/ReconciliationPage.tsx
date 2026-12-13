import { useState } from 'react'
import { toast } from 'sonner'
import { Check, CircleAlert } from 'lucide-react'
import { Button, EmptyState, Metric, Panel, Status } from '../components/ui'
import { useDemoStore } from '../store/useDemoStore'
import { formatINR, getCustomerName } from '../lib/finance'
import { PageHeader } from './shared'
import { shortDate } from './pageUtils'

export function ReconciliationPage() {
  const data = useDemoStore((state) => state.data)
  const [tab, setTab] = useState('All items')
  const [reviewed, setReviewed] = useState<string[]>([])
  const [matchConfirmed, setMatchConfirmed] = useState(false)
  const visible = data.settlements.filter((item) => tab === 'All items' || item.status === tab)
  const matchedCount = data.settlements.filter((item) => item.status !== 'Exception').length
  const inTransitTotal = data.settlements.filter((item) => item.status === 'In transit').reduce((sum, item) => sum + item.amount, 0)
  const exceptions = data.settlements.filter((item) => item.status === 'Exception')
  const exceptionTotal = exceptions.reduce((sum, item) => sum + item.amount, 0)
  const suggestedPayment = data.payments.find((item) => item.status === 'Settled')
  const suggestedInvoice = suggestedPayment && data.invoices.find((item) => item.id === suggestedPayment.invoiceId)
  return <div className="page-stack">
    <PageHeader eyebrow="PAYMENT RECONCILIATION" title="Make every payment add up." subtitle="Review invoice matches, settlement timing and exceptions in one place." />
    <div className="synthetic-note"><span className="online-dot" /> Synthetic settlement records · Match suggestions are illustrative</div>
    <div className="metric-grid metric-grid-3"><Metric label="Matched settlements" value={`${matchedCount} / ${data.settlements.length}`} note="No exception state" /><Metric label="In-transit settlements" value={inTransitTotal} note="Expected over next 3 days" /><Metric label="Exceptions" value={exceptionTotal} tone="warning" note={`${data.settlements.filter((item) => item.status === 'Exception').length} item(s) to review`} /></div>
    <Panel title="Settlement activity" action={<Button variant="secondary" onClick={() => toast.info('Settlement sync is unavailable in this demo')}>Sync settlements</Button>}>
      <div className="tabs" role="tablist">{['All items', 'Settled', 'In transit', 'Exception'].map((item) => <button role="tab" aria-selected={tab === item} className={tab === item ? 'tab-active' : ''} key={item} onClick={() => setTab(item)}>{item}</button>)}</div>
      <div className="table-scroll"><table><thead><tr><th>Provider / reference</th><th>Expected date</th><th className="align-right">Amount</th><th>Settlement status</th><th>Match status</th><th>Action</th></tr></thead><tbody>{visible.map((item) => <tr key={item.id}><td><strong>{item.provider}</strong><small className="mono">{item.reference}</small></td><td>{shortDate(item.expectedAt)}</td><td className="align-right amount">{formatINR(item.amount)}</td><td><Status>{item.status}</Status></td><td>{item.status === 'Exception' ? <Status>Unmatched</Status> : <Status>Matched</Status>}</td><td>{item.status === 'Exception' && <button className="table-action" onClick={() => { setReviewed((list) => [...new Set([...list, item.id])]); toast.success('Marked reviewed locally') }}>{reviewed.includes(item.id) ? 'Reviewed' : 'Review exception'}</button>}</td></tr>)}</tbody></table></div>
      <div className="table-footnote">No bank or payment provider is connected. Settlement sync is unavailable.</div>
    </Panel>
    <div className="dashboard-lower-grid"><Panel title="Invoice match suggestions">{suggestedPayment && suggestedInvoice ? <div className="match-card"><div className="match-check"><Check size={16} /></div><div><strong>{suggestedInvoice.id} · {getCustomerName(data, suggestedPayment.customerId)}</strong><p>{suggestedPayment.method} payment {suggestedPayment.id} · Amount match: {formatINR(suggestedPayment.amount)}</p><small>{matchConfirmed ? 'Confirmed locally · synthetic records unchanged' : 'Suggested match · review before confirming'}</small></div><Button variant="secondary" disabled={matchConfirmed} onClick={() => { setMatchConfirmed(true); toast.success('Match confirmed in local demo state') }}>{matchConfirmed ? 'Match confirmed' : 'Confirm match'}</Button></div> : <EmptyState title="No suggested invoice matches" detail="There are no settled payments to compare." />}{exceptions.map((item) => <div className="match-card" key={item.id}><div className="match-check muted"><CircleAlert size={16} /></div><div><strong>{item.id} · {item.provider}</strong><p>Settlement {formatINR(item.amount)} does not match a recorded payment</p><small>Needs human review · No automatic adjustments</small></div></div>)}</Panel><Panel title="Matching controls"><p className="panel-copy">Suggested matches are based on mock invoice IDs and payment amounts. Confirmation changes only the local demo interface.</p><Button variant="secondary" onClick={() => toast.info('Automatic matching is not enabled for this prototype')}>Review matching rules</Button></Panel></div>
  </div>
}
