import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowDownToLine, ArrowRight, CircleAlert, FileImage } from 'lucide-react'
import { CashFlowChart, PaymentMixChart } from '../components/Charts'
import { Metric, Panel, Status } from '../components/ui'
import { useDemoStore } from '../store/useDemoStore'
import { DEMO_AS_OF_DATE, formatINR, getCustomerName, getFinancialSummary, getPeriodSummary, type ReportPeriod } from '../lib/finance'
import { shortDate } from './pageUtils'

export function DashboardPage() {
  const data = useDemoStore((state) => state.data)
  const summary = getFinancialSummary(data)
  const [period, setPeriod] = useState<ReportPeriod>('Demo period')
  const [cashMonths, setCashMonths] = useState<3 | 6>(6)
  const periodSummary = getPeriodSummary(data, period)
  const recent = data.payments.slice(0, 5)
  const overdueCount = data.invoices.filter((invoice) => invoice.status !== 'Paid' && invoice.dueAt < DEMO_AS_OF_DATE).length
  const settlementExceptions = data.settlements.filter((settlement) => settlement.status === 'Exception')
  const exceptionTotal = settlementExceptions.reduce((sum, settlement) => sum + settlement.amount, 0)
  const ownerFirstName = data.merchant.owner.trim().split(/\s+/)[0] || 'there'
  const customerById = (id: string) => getCustomerName(data, id)
  return <div className="page-stack">
    <div className="page-heading"><div><div className="eyebrow">SUNDAY, 13 DECEMBER 2026</div><h1>Good morning, {ownerFirstName}</h1><p>Here’s the financial pulse of your business today.</p></div><div className="heading-actions"><select className="select-compact" aria-label="Reporting period" value={period} onChange={(event) => setPeriod(event.target.value as ReportPeriod)}><option>Demo period</option><option>December 2026</option><option>November 2026</option><option>Last 90 days</option></select><Link to="/reports" className="button button-secondary"><ArrowDownToLine size={15} /> Reports</Link></div></div>
    <div className="synthetic-note"><span className="online-dot" /> Synthetic merchant data · Demo scenario · Figures are illustrative</div>
    <div className="metric-grid">
      <Metric label="Revenue collected" value={periodSummary.revenue} note={period} />
      <Metric label="Net profit" value={periodSummary.profit} note={period} />
      <Metric label="Cash balance" value={summary.cashBalance} note="demo scenario" />
      <Metric label="Outstanding dues" value={summary.outstanding} tone="warning" note={`${data.customers.length} customers`} />
    </div>
    <div className="dashboard-main-grid">
      <Panel title="Cash flow" action={<select className="select-compact" aria-label="Cash flow period" value={cashMonths} onChange={(event) => setCashMonths(Number(event.target.value) as 3 | 6)}><option value={6}>Last 6 months</option><option value={3}>Last 3 months</option></select>}>
        <div className="chart-legend"><span><i className="legend-green" />Income</span><span><i className="legend-gray" />Expenses</span><span className="chart-caption">Monthly · INR</span></div><CashFlowChart payments={data.payments} expenses={data.expenses} months={cashMonths} />
      </Panel>
      <Panel title="Payment mix" action={<Link className="text-link" to="/transactions">View ledger <ArrowRight size={13} /></Link>}><PaymentMixChart payments={data.payments} /><div className="mix-footnote">Settled synthetic payments · by transaction method</div></Panel>
    </div>
    <div className="dashboard-lower-grid">
      <Panel title="Recent transactions" action={<Link className="text-link" to="/transactions">All transactions <ArrowRight size={13} /></Link>}>
        <div className="table-scroll"><table><thead><tr><th>Customer</th><th>Reference</th><th>Method</th><th>Date</th><th className="align-right">Amount</th><th>Status</th></tr></thead><tbody>{recent.map((payment) => <tr key={payment.id}><td><strong>{customerById(payment.customerId)}</strong><small>{payment.invoiceId}</small></td><td className="mono">{payment.reference}</td><td>{payment.method}</td><td>{shortDate(payment.date)}</td><td className="align-right amount">{formatINR(payment.amount)}</td><td><Status>{payment.status}</Status></td></tr>)}</tbody></table></div>
      </Panel>
      <Panel title="Needs your attention" action={<Link className="text-link" to="/approvals">Review all <ArrowRight size={13} /></Link>}>
        <div className="action-list"><div className="action-item"><span className="action-icon amber"><CircleAlert size={16} /></span><div><strong>Cash flow gap ahead</strong><p>{formatINR(summary.projectedShortage)} projected shortfall in this scenario</p><Link to="/finance">View forecast <ArrowRight size={12} /></Link></div></div><div className="action-item"><span className="action-icon green"><CircleDollarSignSmall /></span><div><strong>Recovery opportunity</strong><p>{formatINR(summary.potentialRecovery)} potential across {overdueCount} overdue invoices</p><Link to="/recovery">Review priorities <ArrowRight size={12} /></Link></div></div><div className="action-item"><span className="action-icon blue"><FileImage size={16} /></span><div><strong>{settlementExceptions.length} settlement {settlementExceptions.length === 1 ? 'needs' : 'need'} review</strong><p>{formatINR(exceptionTotal)} in synthetic exceptions</p><Link to="/reconciliation">Open reconciliation <ArrowRight size={12} /></Link></div></div></div>
      </Panel>
    </div>
    <Panel title="Your AI team" action={<Link to="/assistant" className="text-link">Ask ArthOS <ArrowRight size={13} /></Link>}><div className="activity-feed">{data.activities.slice(0, 3).map((activity) => <div className="activity-row" key={activity.id}><span className="activity-dot" /><div><strong>{activity.action}</strong><p>{activity.detail}</p></div><small>{activity.time}</small><Status>{activity.status}</Status></div>)}</div></Panel>
  </div>
}

function CircleDollarSignSmall() { return <span aria-hidden="true">₹</span> }
