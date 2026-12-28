import { Team } from '../components/Team'
import { useOwner } from '../services/owner'
import { t } from '../i18n'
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
  const owner = useOwner()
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
    month: t(p.month),
    income: p.income / 100,
    expenses: p.expenses / 100,
  }))
  const settlementExceptions = reconciliation.data.exceptions
  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <div className="eyebrow">13 · 12 · 2026</div>
          <h1>
            {t('Welcome')}, {ownerFirstName}
          </h1>
          <p>{t('Your business at a glance')}</p>
        </div>
        <div className="heading-actions">
          <select
            className="select-compact"
            aria-label={t('Reporting period')}
            value={period}
            onChange={(event) => setPeriod(event.target.value)}
          >
            <option value="Last 30 days">{t('Last 30 days')}</option>
            <option value="December 2026">{t('December 2026')}</option>
            <option value="November 2026">{t('November 2026')}</option>
            <option value="Last 90 days">{t('Last 90 days')}</option>
          </select>
          <Link to="/reports" className="button button-secondary">
            <ArrowDownToLine size={15} /> {t('Reports')}
          </Link>
        </div>
      </div>
      <section className="outlook" aria-label={t('Next 7 days')}>
        <div>
          <small>
            {t('Next 7 days')} · {t(owner.data?.demo ? 'Synthetic demo' : 'Preview')}
          </small>
          <h2>{t(summary.projected_shortage_paise ? 'Projected shortfall' : 'Projected balance')}</h2>
          <strong>
            {money(summary.projected_shortage_paise || summary.projected_closing_balance_paise)}
          </strong>
        </div>
        <div>
          <span>{t('Expected receipts')}</span>
          <b>{money(summary.expected_receipts_paise)}</b>
        </div>
        <div>
          <span>{t('Upcoming obligations')}</span>
          <b>{money(summary.upcoming_obligations_paise)}</b>
        </div>
        <Link to="/finance">
          {t('View forecast')} <ArrowRight size={16} />
        </Link>
      </section>
      <div className="metric-grid">
        <Metric label="Invoice revenue" value={money(summary.revenue_paise)} note={period} />
        <Metric label="Net profit" value={money(summary.net_operating_profit_paise)} note={period} />
        <Metric label="Cash balance" value={money(summary.cash_balance_paise)} note={t('Available cash')} />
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
              aria-label={t('Cash flow period')}
              value={cashMonths}
              onChange={(event) => setCashMonths(Number(event.target.value) as 3 | 6)}
            >
              <option value={6}>{t('Full history')}</option>
              <option value={3}>{t('Last 3 months')}</option>
            </select>
          }
        >
          <div className="chart-legend">
            <span>
              <i className="legend-green" />
              {t('Invoice receipts')}
            </span>
            <span>
              <i className="legend-gray" />
              {t('Expenses and bills')}
            </span>
            <span className="chart-caption">{t('Monthly · INR')}</span>
          </div>
          {points.length ? (
            <CashFlowChart points={points} months={cashMonths} />
          ) : (
            <p className="pad">{t('No matching records')}</p>
          )}
        </Panel>
        <Panel
          title="Payment mix"
          action={
            <Link className="text-link" to="/transactions">
              {t('View ledger')} <ArrowRight size={13} />
            </Link>
          }
        >
          {mix.length ? (
            <PaymentMixChart payments={mix} />
          ) : (
            <p className="pad">{t('No matching records')}</p>
          )}
          <div className="mix-footnote">{t('Successful invoice allocations · by transaction method')}</div>
        </Panel>
      </div>
      <div className="dashboard-lower-grid">
        <Panel
          title="Recent transactions"
          action={
            <Link className="text-link" to="/transactions">
              {t('All transactions')} <ArrowRight size={13} />
            </Link>
          }
        >
          <div className="table-scroll" role="region" tabIndex={0} aria-label={t('Recent transactions')}>
            <table>
              <thead>
                <tr>
                  <th>{t('Direction')}</th>
                  <th>{t('Reference')}</th>
                  <th>{t('Method')}</th>
                  <th>{t('Date')}</th>
                  <th className="align-right">{t('Amount')}</th>
                  <th>{t('Status')}</th>
                </tr>
              </thead>
              <tbody>
                {ledger.data.items.map((p) => (
                  <tr key={p.id}>
                    <td>{t(p.direction)}</td>
                    <td>{p.provider_reference || '—'}</td>
                    <td>{t(p.method)}</td>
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
              {t('Review all')} <ArrowRight size={13} />
            </Link>
          }
        >
          <div className="action-list">
            <div className="action-item">
              <span className="action-icon amber">
                <CircleAlert size={16} />
              </span>
              <div>
                <strong>{t('Seven-day forecast')}</strong>
                <p>
                  {money(summary.projected_shortage_paise)} {t('projected shortfall in this scenario')}
                </p>
                <Link to="/finance">
                  {t('View forecast')} <ArrowRight size={12} />
                </Link>
              </div>
            </div>
            <div className="action-item">
              <span className="action-icon green">
                <CircleDollarSignSmall />
              </span>
              <div>
                <strong>{t('Recovery opportunity')}</strong>
                <p>
                  {money(summary.potential_recovery_paise)} {t('potential · uncertain')}
                </p>
                <Link to="/recovery">
                  {t('Review priorities')} <ArrowRight size={12} />
                </Link>
              </div>
            </div>
            <div className="action-item">
              <span className="action-icon blue">
                <FileImage size={16} />
              </span>
              <div>
                <strong>
                  {settlementExceptions.length} {t('Settlements to review')}
                </strong>
                <p>
                  {money(reconciliation.data.discrepancy_paise)} {t('Variance')}
                </p>
                <Link to="/reconciliation">
                  {t('Open reconciliation')} <ArrowRight size={12} />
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
            {t('Ask Munshi')} <ArrowRight size={13} />
          </Link>
        }
      >
        <Team />
        <Activity runs={runs.data.slice(0, 3)} />
      </Panel>
    </div>
  )
}

function CircleDollarSignSmall() {
  return <span aria-hidden="true">₹</span>
}
