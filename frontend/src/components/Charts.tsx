import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, ComposedChart, Legend, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { initialDemoData } from '../data/mockData'
import { getMonthlyFlow, getSettledByMethod } from '../lib/finance'
import type { Expense, Payment } from '../types'

const paymentColors: Record<string, string> = {
  UPI: '#169b62',
  Card: '#18181b',
  Cash: '#9ca3af',
  'Bank transfer': '#d4d4d8',
}

const compactINR = (value: number) => value >= 100000 ? `₹${(value / 100000).toFixed(1)}L` : `₹${Math.round(value / 1000)}k`

export function CashFlowChart({
  payments = initialDemoData.payments,
  expenses = initialDemoData.expenses,
  forecast = false,
  months = 6,
}: {
  payments?: Payment[]
  expenses?: Expense[]
  forecast?: boolean
  months?: 3 | 6
}) {
  const history = getMonthlyFlow(payments, expenses)
  const actual = history.slice(-months)
  const average = history.slice(-3).reduce((totals, item) => ({
    income: totals.income + item.income / 3,
    expenses: totals.expenses + item.expenses / 3,
  }), { income: 0, expenses: 0 })
  const forecastData = [
    { month: 'Jan*', ...average },
    { month: 'Feb*', ...average },
    { month: 'Mar*', ...average },
  ]
  const data = forecast ? [...history.slice(-3), ...forecastData] : actual
  return (
    <div className="chart-wrap chart-tall">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 8, right: 14, left: -18, bottom: 0 }}>
          <defs><linearGradient id="incomeFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#169b62" stopOpacity={0.14} /><stop offset="95%" stopColor="#169b62" stopOpacity={0} /></linearGradient></defs>
          <CartesianGrid stroke="#f0f0f1" vertical={false} />
          <XAxis dataKey="month" axisLine={false} tickLine={false} tick={{ fill: '#71717a', fontSize: 11 }} dy={8} />
          <YAxis axisLine={false} tickLine={false} tickFormatter={compactINR} tick={{ fill: '#71717a', fontSize: 10 }} />
          <Tooltip formatter={(value) => compactINR(Number(value))} contentStyle={{ border: '1px solid #e4e4e7', borderRadius: 6, fontSize: 12 }} />
          <Area type="monotone" dataKey="income" name="Income" stroke="#169b62" strokeWidth={2} fill="url(#incomeFill)" />
          <Area type="monotone" dataKey="expenses" name="Expenses" stroke="#a1a1aa" strokeWidth={1.5} fill="transparent" strokeDasharray={forecast ? '4 3' : undefined} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

export function PaymentMixChart({ payments = initialDemoData.payments }: { payments?: Payment[] }) {
  const paymentMix = getSettledByMethod(payments).map((item) => ({ ...item, color: paymentColors[item.name] }))
  const total = payments.filter((payment) => payment.status === 'Settled').reduce((sum, payment) => sum + payment.amount, 0)
  return <div className="mix-chart">
    <div className="chart-wrap mix-donut"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={paymentMix} dataKey="value" nameKey="name" innerRadius={45} outerRadius={64} paddingAngle={2} stroke="none">{paymentMix.map((item) => <Cell key={item.name} fill={item.color} />)}</Pie><Tooltip formatter={(value) => `${value}%`} /></PieChart></ResponsiveContainer><div className="donut-label"><strong>{compactINR(total)}</strong><small>collected</small></div></div>
    <div className="mix-legend">{paymentMix.map((item) => <div key={item.name}><span><i style={{ background: item.color }} />{item.name}</span><strong>{item.value}%</strong></div>)}</div>
  </div>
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
  const data = getMonthlyFlow(payments, expenses).slice(-months).map((item) => ({
    month: item.month,
    sales: item.income / 1000,
    profit: (item.income - item.expenses) / 1000,
  }))
  return <div className="chart-wrap chart-tall"><ResponsiveContainer width="100%" height="100%"><ComposedChart data={data} margin={{ top: 8, right: 0, left: -22, bottom: 0 }}><CartesianGrid stroke="#f0f0f1" vertical={false} /><XAxis dataKey="month" axisLine={false} tickLine={false} tick={{ fill: '#71717a', fontSize: 11 }} dy={8} /><YAxis axisLine={false} tickLine={false} tickFormatter={(value) => `₹${value}k`} tick={{ fill: '#71717a', fontSize: 10 }} /><Tooltip formatter={(value) => `₹${value}k`} contentStyle={{ border: '1px solid #e4e4e7', borderRadius: 6, fontSize: 12 }} /><Legend wrapperStyle={{ fontSize: 11, paddingTop: 10 }} /><Bar dataKey="sales" name="Sales" fill="#169b62" radius={[3, 3, 0, 0]} barSize={20} /><Bar dataKey="profit" name="Profit" fill="#a7e0c3" radius={[3, 3, 0, 0]} barSize={20} /></ComposedChart></ResponsiveContainer></div>
}

export function PaymentMethodBars({ payments = initialDemoData.payments }: { payments?: Payment[] }) {
  const paymentMix = getSettledByMethod(payments).map((item) => ({ ...item, color: paymentColors[item.name] }))
  return <div className="chart-wrap chart-medium"><ResponsiveContainer width="100%" height="100%"><BarChart data={paymentMix} layout="vertical" margin={{ left: 2, right: 18, top: 5, bottom: 0 }}><XAxis type="number" hide /><YAxis type="category" dataKey="name" axisLine={false} tickLine={false} width={90} tick={{ fill: '#52525b', fontSize: 11 }} /><Tooltip formatter={(value) => `${value}%`} /><Bar dataKey="value" radius={[0, 3, 3, 0]} barSize={15}>{paymentMix.map((item) => <Cell key={item.name} fill={item.color} />)}</Bar></BarChart></ResponsiveContainer></div>
}
