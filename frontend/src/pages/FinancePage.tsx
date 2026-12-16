import { t } from '../i18n'
import { Panel, Metric } from '../components/ui'
import { useApi, money, type Summary } from '../services/api'
import { PageHeader } from './shared'
import { AgentPanel, Grid, Loading, Records } from './workspace'
import { CashFlowChart } from '../components/Charts'

import { openPayment } from '../services/munshi'
function payment(search: string) {
  return (
    <button className="text-link" onClick={() => openPayment(search)}>
      {t('Record payment')}
    </button>
  )
}
type Invoice = {
  invoice_number: string
  due_on: string
  status: string
  total_paise: number
  paid_paise: number
  outstanding_paise: number
}
type Customer = {
  name: string
  preferred_language: string
  open_invoice_count: number
  outstanding_paise: number
}
export function FinancePage() {
  const q = useApi<{
    week: Summary
    month: Summary
    bills: { id: string; due_at: string; status: string; amount_paise: number }[]
  }>('/analysis/finance')
  if (!q.data) return <Loading queries={[q]} />
  const { week: f, month, bills } = q.data
  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="FINANCE MANAGER"
        title="Know where you stand."
        subtitle="Last 30 days · Synthetic INR ledger as of 13 Dec 2026"
      />
      <div className="metric-grid">
        <Metric label="Invoice revenue" value={money(f.revenue_paise)} />
        <Metric label="Cost of goods" value={money(f.cost_of_goods_sold_paise)} />
        <Metric label="Operating expenses" value={money(f.operating_expenses_paise)} />
        <Metric label="Operating profit" value={money(f.net_operating_profit_paise)} />
      </div>
      <div className="dashboard-main-grid">
        <Panel title="Forecast · expected receipts and obligations">
          <CashFlowChart
            points={[f, month].map((r, i) => ({
              month: t(i ? '30 days' : '7 days'),
              income: r.expected_receipts_paise / 100,
              expenses: r.upcoming_obligations_paise / 100,
            }))}
          />
        </Panel>
        <Panel title="Cash position">
          <div className="cash-summary">
            <span>{t('Available cash')}</span>
            <strong>{money(f.cash_balance_paise)}</strong>
            <div className="cash-equation">
              {[f, month].map((r, i) => (
                <div key={i}>
                  <b>{t(i ? 'Next 30 days' : 'Next 7 days')}</b>
                  <span>
                    {t('Due')} {money(r.upcoming_obligations_paise)} · {t('Expected receipts')}{' '}
                    {money(r.expected_receipts_paise)}
                  </span>
                  <b>
                    {t('Projected balance')} {money(r.projected_closing_balance_paise)}
                  </b>
                </div>
              ))}
            </div>
            <p>
              {t('Projected shortfall')} · {money(f.projected_shortage_paise)}
            </p>
          </div>
        </Panel>
      </div>
      <Panel title="Supplier bills · face amounts">
        <Grid
          labels={['Due', 'Bill', 'Status', 'Amount']}
          rows={bills.map((b) => [b.due_at.slice(0, 10), b.id, b.status, money(b.amount_paise)])}
        />
      </Panel>
      <Records<Invoice>
        path="/invoices"
        title="Invoices"
        filters={[['status', ['paid', 'unpaid', 'partially_paid', 'overdue']]]}
        labels={['Invoice', 'Due', 'Status', 'Total', 'Paid', 'Balance', 'Action']}
        row={(r) => [
          r.invoice_number,
          r.due_on,
          r.status,
          money(r.total_paise),
          money(r.paid_paise),
          money(r.outstanding_paise),
          r.outstanding_paise ? payment(r.invoice_number) : '—',
        ]}
      />
      <Records<Customer>
        path="/customers"
        title="Customers"
        labels={['Customer', 'Language', 'Open invoices', 'Outstanding', 'Action']}
        row={(r) => [
          r.name,
          r.preferred_language,
          r.open_invoice_count,
          money(r.outstanding_paise),
          r.outstanding_paise ? payment(r.name) : '—',
        ]}
      />
      <AgentPanel agent="finance" />
    </div>
  )
}
