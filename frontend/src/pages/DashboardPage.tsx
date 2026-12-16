import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowDownToLine, ArrowRight, CircleAlert, FileImage } from 'lucide-react'
import { CashFlowChart, PaymentMixChart } from '../components/Charts'
import { Metric, Panel, Status } from '../components/ui'
import { useApi, money, type Summary, type Run, type Me, type Page } from '../services/api'
import type { Payment } from '../types'
import { Loading, Activity, type LedgerRow } from './workspace'

export function DashboardPage() {
  const [period, setPeriod] = useState('Last 30 days')
  const [cashMonths, setCashMonths] = useState<3 | 6>(6)
  const range =
    period === 'November 2026'
      ? 'period_start=2026-11-01&period_end=2026-11-30'
      : period === 'December 2026'
        ? 'period_start=2026-12-01'
        : period === 'Last 90 days'
          ? 'period_start=2026-09-15'
          : ''
  const finance = useApi<Summary>('/financial-summary?as_of=2026-12-13&' + range)
  const me = useApi<Me>('/me')
  const overview = useApi<{
    history: { month: string; income: number; expenses: number }[]
    mix: Record<string, number>
  }>('/overview')
  const ledger = useApi<Page<LedgerRow>>('/transactions?page_size=5')
  const reconciliation = useApi<{ exceptions: unknown[]; discrepancy_paise: number }>('/reconciliation')
  const runs = useApi<Run[]>('/activity')
  const queries = [finance, me, overview, ledger, reconciliation, runs]
  if (!finance.data || !me.data || !overview.data || !ledger.data || !reconciliation.data || !runs.data)
    return <Loading queries={queries} />
  const summary = finance.data
  const ownerFirstName = me.data.merchant.owner_name?.split(' ')[0] || 'there'
  const methods: Record<string, Payment['method']> = {
    upi: 'UPI',
    card: 'Card',
    cash: 'Cash',
    bank_transfer: 'Bank transfer',
  }
  const mix: Payment[] = Object.entries(overview.data.mix).map(([k, v]) => ({
    id: k,
    method: methods[k],
    amount: v / 100,
    status: 'Settled',
    date: '',
    reference: '',
    invoiceId: '',
    customerId: '',
  }))
  const points = overview.data.history.map((p) => ({
    ...p,
    income: p.income / 100,
    expenses: p.expenses / 100,
  }))
  const settlementExceptions = reconciliation.data.exceptions
  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <div className="eyebrow">SUNDAY, 13 DECEMBER 2026</div>
          <h1>Good morning, {ownerFirstName}</h1>
          <p>Here’s the financial pulse of your business today.</p>
        </div>
        <div className="heading-actions">
          <select
            className="select-compact"
            aria-label="Reporting period"
            value={period}
            onChange={(event) => setPeriod(event.target.value)}
          >
            <option>Last 30 days</option>
            <option>December 2026</option>
            <option>November 2026</option>
            <option>Last 90 days</option>
          </select>
          <Link to="/reports" className="button button-secondary">
            <ArrowDownToLine size={15} /> Reports
          </Link>
        </div>
      </div>
      <div className="synthetic-note">
        <span className="online-dot" /> Synthetic merchant data · Demo scenario · Figures are illustrative
      </div>
      <div className="metric-grid">
        <Metric label="Invoice revenue" value={money(summary.revenue_paise)} note={period} />
        <Metric label="Net profit" value={money(summary.net_operating_profit_paise)} note={period} />
        <Metric label="Cash balance" value={money(summary.cash_balance_paise)} note="demo scenario" />
        <Metric
          label="Outstanding dues"
          value={money(summary.receivables_paise)}
          tone="warning"
          note={'Open invoices'}
        />
      </div>
      <div className="dashboard-main-grid">
        <Panel
          title="Cash flow"
          action={
            <select
              className="select-compact"
              aria-label="Cash flow period"
              value={cashMonths}
              onChange={(event) => setCashMonths(Number(event.target.value) as 3 | 6)}
            >
              <option value={6}>Full history</option>
              <option value={3}>Last 3 months</option>
            </select>
          }
        >
          <div className="chart-legend">
            <span>
              <i className="legend-green" />
              Invoice receipts
            </span>
            <span>
              <i className="legend-gray" />
              Expenses and bills
            </span>
            <span className="chart-caption">Monthly · INR</span>
          </div>
          <CashFlowChart points={points} months={cashMonths} />
        </Panel>
        <Panel
          title="Payment mix"
          action={
            <Link className="text-link" to="/transactions">
              View ledger <ArrowRight size={13} />
            </Link>
          }
        >
          <PaymentMixChart payments={mix} />
          <div className="mix-footnote">Successful invoice allocations · by transaction method</div>
        </Panel>
      </div>
      <div className="dashboard-lower-grid">
        <Panel
          title="Recent transactions"
          action={
            <Link className="text-link" to="/transactions">
              All transactions <ArrowRight size={13} />
            </Link>
          }
        >
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Direction</th>
                  <th>Reference</th>
                  <th>Method</th>
                  <th>Date</th>
                  <th className="align-right">Amount</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {ledger.data.items.map((p) => (
                  <tr key={p.id}>
                    <td>{p.direction}</td>
                    <td>{p.provider_reference || '—'}</td>
                    <td>{p.method}</td>
                    <td>{p.occurred_at.slice(0, 10)}</td>
                    <td className="align-right">{money(p.amount_paise)}</td>
                    <td>
                      <Status>{p.status}</Status>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
        <Panel
          title="Needs your attention"
          action={
            <Link className="text-link" to="/approvals">
              Review all <ArrowRight size={13} />
            </Link>
          }
        >
          <div className="action-list">
            <div className="action-item">
              <span className="action-icon amber">
                <CircleAlert size={16} />
              </span>
              <div>
                <strong>Seven-day forecast</strong>
                <p>{money(summary.projected_shortage_paise)} projected shortfall in this scenario</p>
                <Link to="/finance">
                  View forecast <ArrowRight size={12} />
                </Link>
              </div>
            </div>
            <div className="action-item">
              <span className="action-icon green">
                <CircleDollarSignSmall />
              </span>
              <div>
                <strong>Recovery opportunity</strong>
                <p>{money(summary.potential_recovery_paise)} potential · uncertain</p>
                <Link to="/recovery">
                  Review priorities <ArrowRight size={12} />
                </Link>
              </div>
            </div>
            <div className="action-item">
              <span className="action-icon blue">
                <FileImage size={16} />
              </span>
              <div>
                <strong>
                  {settlementExceptions.length} settlement{' '}
                  {settlementExceptions.length === 1 ? 'needs' : 'need'} review
                </strong>
                <p>{money(reconciliation.data.discrepancy_paise)} variance</p>
                <Link to="/reconciliation">
                  Open reconciliation <ArrowRight size={12} />
                </Link>
              </div>
            </div>
          </div>
        </Panel>
      </div>
      <Panel
        title="Your AI team"
        action={
          <Link to="/assistant" className="text-link">
            Ask ArthOS <ArrowRight size={13} />
          </Link>
        }
      >
        <Activity runs={runs.data.slice(0, 3)} />
      </Panel>
    </div>
  )
}

function CircleDollarSignSmall() {
  return <span aria-hidden="true">₹</span>
}
