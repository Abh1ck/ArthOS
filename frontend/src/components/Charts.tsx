import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { t } from '../i18n'
import { initialDemoData } from '../data/mockData'
import { getMonthlyFlow, getSettledByMethod } from '../lib/finance'
import type { Expense, Payment } from '../types'

const paymentColors: Record<string, string> = {
  UPI: 'var(--green)',
  Card: 'var(--chart-neutral)',
  Cash: '#9ca3af',
  'Bank transfer': 'var(--chart-muted)',
}

const compactINR = (value: number) =>
  Math.abs(value) < 1000
    ? '₹' + Math.round(value)
    : value >= 100000
      ? `₹${(value / 100000).toFixed(1)}L`
      : `₹${Math.round(value / 1000)}k`
const tooltipStyle = {
  border: '1px solid var(--border)',
  borderRadius: 6,
  backgroundColor: 'var(--surface-raised)',
  color: 'var(--text)',
  fontSize: 12,
}

export function CashFlowChart({
  payments = initialDemoData.payments,
  expenses = initialDemoData.expenses,
  points,
  forecast = false,
  months = 6,
}: {
  payments?: Payment[]
  expenses?: Expense[]
  points?: { month: string; income: number; expenses?: number }[]
  forecast?: boolean
  months?: 3 | 6
}) {
  const history = points ? [] : getMonthlyFlow(payments, expenses)
  const actual = history.slice(-months)
  const average = history.slice(-3).reduce(
    (totals, item) => ({
      income: totals.income + item.income / 3,
      expenses: totals.expenses + item.expenses / 3,
    }),
    { income: 0, expenses: 0 },
  )
  const forecastData = [
    { month: 'Jan*', ...average },
    { month: 'Feb*', ...average },
    { month: 'Mar*', ...average },
  ]
  const data = points?.slice(-months) ?? (forecast ? [...history.slice(-3), ...forecastData] : actual)
  if (!data.length) return <p className="pad">{t('No matching records')}</p>
  return (
    <div
      className="chart-wrap chart-tall"
      role="group"
      aria-label={data
        .map(
          (d) =>
            d.month +
            ' · ' +
            t('Income') +
            ' ₹' +
            d.income +
            (d.expenses != null ? ' · ' + t('Expenses') + ' ₹' + d.expenses : ''),
        )
        .join(', ')}
    >
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 8, right: 14, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="incomeFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="var(--green)" stopOpacity={0.14} />
              <stop offset="95%" stopColor="var(--green)" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
          <XAxis
            dataKey="month"
            axisLine={false}
            tickLine={false}
            tick={{ fill: 'var(--text-secondary)', fontSize: 12 }}
            dy={8}
          />
          <YAxis
            axisLine={false}
            tickLine={false}
            tickFormatter={compactINR}
            tick={{ fill: 'var(--text-secondary)', fontSize: 12 }}
          />
          <Tooltip formatter={(value) => compactINR(Number(value))} contentStyle={tooltipStyle} />
          <Area
            isAnimationActive={false}
            type="monotone"
            dataKey="income"
            name={t('Income')}
            stroke="var(--green)"
            strokeWidth={2}
            fill="url(#incomeFill)"
          />
          <Area
            isAnimationActive={false}
            type="monotone"
            dataKey="expenses"
            name={t('Expenses')}
            stroke="var(--text-muted)"
            strokeWidth={1.5}
            fill="transparent"
            strokeDasharray={forecast ? '4 3' : undefined}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

export function PaymentMixChart({ payments = initialDemoData.payments }: { payments?: Payment[] }) {
  const paymentMix = getSettledByMethod(payments).map((item) => ({
    ...item,
    color: paymentColors[item.name],
  }))
  const total = payments
    .filter((payment) => payment.status === 'Settled')
    .reduce((sum, payment) => sum + payment.amount, 0)
  return (
    <div className="mix-chart">
      <div className="chart-wrap mix-donut">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              isAnimationActive={false}
              data={paymentMix}
              dataKey="value"
              nameKey="name"
              innerRadius={45}
              outerRadius={64}
              paddingAngle={2}
              stroke="none"
            >
              {paymentMix.map((item) => (
                <Cell key={item.name} fill={item.color} />
              ))}
            </Pie>
            <Tooltip formatter={(value) => `${value}%`} contentStyle={tooltipStyle} />
          </PieChart>
        </ResponsiveContainer>
        <div className="donut-label">
          <strong>{compactINR(total)}</strong>
          <small>{t('collected')}</small>
        </div>
      </div>
      <div className="mix-legend">
        {paymentMix.map((item) => (
          <div key={item.name}>
            <span>
              <i style={{ background: item.color }} />
              {t(item.name)}
            </span>
            <strong>{item.value}%</strong>
          </div>
        ))}
      </div>
    </div>
  )
}

export function RevenueBars({
  payments = initialDemoData.payments,
  expenses = initialDemoData.expenses,
  months = 6,
}: {
  payments?: Payment[]
  expenses?: Expense[]
  months?: 3 | 6
}) {
  const data = getMonthlyFlow(payments, expenses)
    .slice(-months)
    .map((item) => ({
      month: item.month,
      sales: item.income / 1000,
      profit: (item.income - item.expenses) / 1000,
    }))
  return (
    <div className="chart-wrap chart-tall">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={data} margin={{ top: 8, right: 0, left: 0, bottom: 0 }}>
          <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
          <XAxis
            dataKey="month"
            axisLine={false}
            tickLine={false}
            tick={{ fill: 'var(--text-secondary)', fontSize: 12 }}
            dy={8}
          />
          <YAxis
            axisLine={false}
            tickLine={false}
            tickFormatter={(value) => `₹${value}k`}
            tick={{ fill: 'var(--text-secondary)', fontSize: 12 }}
          />
          <Tooltip formatter={(value) => `₹${value}k`} contentStyle={tooltipStyle} />
          <Legend wrapperStyle={{ fontSize: 12, paddingTop: 10, color: 'var(--text-secondary)' }} />
          <Bar dataKey="sales" name="Sales" fill="var(--green)" radius={[3, 3, 0, 0]} barSize={20} />
          <Bar dataKey="profit" name="Profit" fill="var(--chart-profit)" radius={[3, 3, 0, 0]} barSize={20} />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  )
}

export function PaymentMethodBars({ payments = initialDemoData.payments }: { payments?: Payment[] }) {
  const paymentMix = getSettledByMethod(payments).map((item) => ({
    ...item,
    color: paymentColors[item.name],
  }))
  return (
    <div className="chart-wrap chart-medium">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={paymentMix} layout="vertical" margin={{ left: 2, right: 18, top: 5, bottom: 0 }}>
          <XAxis type="number" hide />
          <YAxis
            type="category"
            dataKey="name"
            axisLine={false}
            tickLine={false}
            width={90}
            tick={{ fill: 'var(--text-secondary)', fontSize: 12 }}
          />
          <Tooltip formatter={(value) => `${value}%`} contentStyle={tooltipStyle} />
          <Bar dataKey="value" radius={[0, 3, 3, 0]} barSize={15}>
            {paymentMix.map((item) => (
              <Cell key={item.name} fill={item.color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
