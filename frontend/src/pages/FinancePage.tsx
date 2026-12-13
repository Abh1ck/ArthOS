import { Link } from 'react-router-dom'
import { ArrowRight, CircleAlert } from 'lucide-react'
import { CashFlowChart } from '../components/Charts'
import { Metric, Panel } from '../components/ui'
import { useDemoStore } from '../store/useDemoStore'
import { formatINR, getFinancialSummary } from '../lib/finance'
import { PageHeader } from './shared'
import { shortDate } from './pageUtils'

export function FinancePage() {
  const data = useDemoStore((state) => state.data)
  const summary = getFinancialSummary(data)
  return <div className="page-stack">
    <PageHeader eyebrow="FINANCE MANAGER" title="Know where you stand." subtitle="A clear view of income, costs and the cash ahead." />
    <div className="synthetic-note"><span className="online-dot" /> Synthetic demo records · Forecast is illustrative, not financial advice</div>
    <div className="metric-grid metric-grid-3"><Metric label="Revenue collected" value={summary.revenue} note="Demo records" /><Metric label="Recorded expenses" value={summary.expenses} note="Paid expenses" /><Metric label="Net profit (demo)" value={summary.profit} note="Revenue minus paid expenses" /></div>
    <div className="dashboard-main-grid"><Panel title="Cash flow forecast" action={<span className="forecast-label">3 months · Illustrative</span>}><div className="chart-legend"><span><i className="legend-green" />Income</span><span><i className="legend-gray" />Expenses</span></div><CashFlowChart forecast /></Panel><Panel title="Cash position"><div className="cash-summary"><span>Current cash balance</span><strong>{formatINR(summary.cashBalance)}</strong><small>Scenario assumptions, not a connected bank balance.</small><div className="cash-equation"><span>Upcoming obligations</span><strong>− {formatINR(summary.upcomingObligations)}</strong><span>Expected receipts (counted once)</span><strong>+ {formatINR(summary.expectedReceipts)}</strong><div><b>Projected shortage</b><b className="negative">{formatINR(summary.projectedShortage)}</b></div></div></div></Panel></div>
    <div className="dashboard-lower-grid"><Panel title="Upcoming obligations" action={<span className="amount">{formatINR(summary.upcomingObligations)} total</span>}><ObligationsList /></Panel><Panel title="Cash flow attention"><div className="alert-card"><span className="action-icon amber"><CircleAlert size={17} /></span><div><strong>Projected shortfall of {formatINR(summary.projectedShortage)}</strong><p>Upcoming obligations total {formatINR(summary.upcomingObligations)}. Expected receipts of {formatINR(summary.expectedReceipts)} are included once in this scenario.</p><Link className="text-link" to="/recovery">Review potential recovery of {formatINR(summary.potentialRecovery)} <ArrowRight size={13} /></Link></div></div></Panel></div>
  </div>
}

function ObligationsList() {
  const data = useDemoStore((state) => state.data)
  return <div className="simple-list">{data.expenses.filter((item) => item.status === 'Upcoming').map((item) => <div key={item.id}><span><strong>{item.label}</strong><small>{shortDate(item.dueAt)} · {item.category}</small></span><b>{formatINR(item.amount)}</b></div>)}</div>
}
