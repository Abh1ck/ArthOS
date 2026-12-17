import { t } from '../i18n'
import { Panel, Metric } from '../components/ui'
import { money, useApi } from '../services/api'
import { PageHeader } from './shared'
import { AgentPanel, Grid, Loading } from './workspace'
import { CashFlowChart } from '../components/Charts'
type Product = { name: string; units_sold: string; revenue_paise: number; gross_profit_paise: number | null }
type Period = {
  total_revenue_paise: number
  product_performance: Product[]
  revenue_by_day: { day: string; revenue_paise: number }[]
}
type Comparison = {
  start: string
  end: string
  revenue_paise: number
  expenses_paise: number
  profit_paise: number | null
}
type Growth = {
  periods: Comparison[]
  explanation: string
  current: Period
  previous: Period
  expense_change_paise: number
  repeat_customers: number
  declining_paise: Record<string, number>
}
export function GrowthPage() {
  const q = useApi<Growth>('/analysis/growth')
  if (!q.data) return <Loading queries={[q]} />
  const d = q.data
  return (
    <div className="page-stack">
      <PageHeader eyebrow="GROWTH INSIGHTS" title="Find the signal in your sales." subtitle={d.explanation} />
      <div className="metric-grid">
        <Metric label="Last 30 days" value={money(d.current.total_revenue_paise)} />
        <Metric label="Previous 30 days" value={money(d.previous.total_revenue_paise)} />
        <Metric label="Expense change" value={money(d.expense_change_paise)} />
        <Metric label="Repeat customers" value={String(d.repeat_customers)} />
      </div>
      <div className="dashboard-main-grid">
        <Panel title="Revenue · recent selling days">
          <CashFlowChart
            points={d.current.revenue_by_day.map((r) => ({
              month: r.day.slice(5),
              income: r.revenue_paise / 100,
            }))}
          />
        </Panel>
        <Panel title="Declining SKU categories">
          <Grid
            labels={['Code', 'Revenue decrease']}
            rows={Object.entries(d.declining_paise).map(([k, v]) => [k, money(v)])}
          />
        </Panel>
      </div>
      <Panel title="Performance comparisons">
        <Grid
          labels={['Period', 'Revenue', 'Operating expenses', 'Operating profit']}
          rows={d.periods.map((p) => [
            p.start + ' → ' + p.end,
            money(p.revenue_paise),
            money(p.expenses_paise),
            money(p.profit_paise),
          ])}
        />
        {d.periods.some((p) => p.profit_paise === null) && (
          <p className="pad">{t('Profit unavailable without recorded costs')}</p>
        )}
      </Panel>
      <Panel title="Product profitability">
        <Grid
          labels={['Product', 'Units', 'Revenue', 'Gross profit']}
          rows={d.current.product_performance.map((p) => [
            p.name,
            p.units_sold,
            money(p.revenue_paise),
            money(p.gross_profit_paise),
          ])}
        />
      </Panel>
      <AgentPanel agent="growth" />
    </div>
  )
}
