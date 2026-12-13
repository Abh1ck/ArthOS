import { useState } from 'react'
import { Link } from 'react-router-dom'
import { toast } from 'sonner'
import { ArrowDownToLine, ArrowRight } from 'lucide-react'
import { RevenueBars } from '../components/Charts'
import { Button, Panel } from '../components/ui'
import { useDemoStore } from '../store/useDemoStore'
import { formatINR, getCustomerName, getFinancialSummary, getPeriodSummary, type ReportPeriod } from '../lib/finance'
import { PageHeader } from './shared'

export function ReportsPage() {
  const data = useDemoStore((state) => state.data)
  const [period, setPeriod] = useState<ReportPeriod>('December 2026')
  const exportCsv = () => {
    const rows = [['Transaction ID', 'Customer', 'Invoice', 'Date', 'Method', 'Status', 'Amount INR'], ...data.payments.map((item) => [item.id, getCustomerName(data, item.customerId), item.invoiceId, item.date, item.method, item.status, item.amount.toString()])]
    const csv = rows.map((row) => row.map((field) => `"${field.replaceAll('"', '""')}"`).join(',')).join('\r\n')
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = 'arthos-demo-transactions.csv'
    anchor.click()
    URL.revokeObjectURL(url)
    toast.success('CSV exported from synthetic demo records')
  }
  const summary = getFinancialSummary(data)
  const periodSummary = getPeriodSummary(data, period)
  return <div className="page-stack">
    <PageHeader eyebrow="REPORTS" title="Useful numbers, clearly presented." subtitle="Explore financial, recovery and reconciliation snapshots from the demo ledger." actions={<Button variant="secondary" onClick={exportCsv}><ArrowDownToLine size={15} /> Export transactions CSV</Button>} />
    <div className="synthetic-note"><span className="online-dot" /> Reports contain synthetic demo records only</div>
    <Panel title="Financial summary" action={<select value={period} className="select-compact" onChange={(event) => setPeriod(event.target.value as ReportPeriod)}><option>December 2026</option><option>November 2026</option><option>Last 90 days</option><option>Demo period</option></select>}>
      <div className="report-stat-grid"><ReportStat label="Collected revenue" value={formatINR(periodSummary.revenue)} /><ReportStat label="Paid expenses" value={formatINR(periodSummary.expenses)} /><ReportStat label="Open receivables" value={formatINR(summary.outstanding)} /><ReportStat label="Upcoming obligations" value={formatINR(summary.upcomingObligations)} /></div><div className="report-chart"><RevenueBars payments={data.payments} expenses={data.expenses} /></div>
    </Panel>
    <div className="dashboard-lower-grid"><Panel title="Recovery report"><div className="report-list"><div><span>Open invoices</span><b>{data.invoices.filter((item) => item.status !== 'Paid').length}</b></div><div><span>Overdue balance</span><b>{formatINR(summary.overdue)}</b></div><div><span>Potential recovery estimate</span><b>{formatINR(summary.potentialRecovery)}</b></div></div><Link to="/recovery" className="text-link">Open recovery <ArrowRight size={13} /></Link></Panel><Panel title="Reconciliation report"><div className="report-list"><div><span>Settled</span><b>{data.settlements.filter((item) => item.status === 'Settled').length}</b></div><div><span>In transit</span><b>{data.settlements.filter((item) => item.status === 'In transit').length}</b></div><div><span>Exceptions</span><b>{data.settlements.filter((item) => item.status === 'Exception').length}</b></div></div><Link to="/reconciliation" className="text-link">Open reconciliation <ArrowRight size={13} /></Link></Panel></div>
    <div className="report-period-note">Financial summary reflects {period}. Trend chart shows the full synthetic demo period. This dataset is not audited or tax-ready.</div>
  </div>
}

function ReportStat({ label, value }: { label: string; value: string }) {
  return <div className="report-stat"><span>{label}</span><strong>{value}</strong></div>
}
