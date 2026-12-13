import type { DemoData, FinancialSummary } from '../types'
import type { Expense, Payment } from '../types'

export const DEMO_AS_OF_DATE = '2026-12-13'

export const getFinancialSummary = (data: DemoData): FinancialSummary => {
  const revenue = data.payments
    .filter((payment) => payment.status === 'Settled')
    .reduce((total, payment) => total + payment.amount, 0)
  const expenses = data.expenses
    .filter((expense) => expense.status === 'Paid')
    .reduce((total, expense) => total + expense.amount, 0)
  const outstanding = data.invoices
    .filter((invoice) => invoice.status !== 'Paid')
    .reduce((total, invoice) => total + invoice.amount - invoice.paidAmount, 0)
  const overdue = data.invoices
    .filter((invoice) => invoice.status !== 'Paid' && invoice.dueAt < DEMO_AS_OF_DATE)
    .reduce((total, invoice) => total + invoice.amount - invoice.paidAmount, 0)
  const upcomingObligations = data.expenses
    .filter((expense) => expense.status === 'Upcoming')
    .reduce((total, expense) => total + expense.amount, 0)

  // The committed scenario includes ₹12,000 of near-term receipts only once.
  const expectedReceipts = 12000
  const cashBalance = 50000
  const projectedShortage = Math.max(0, upcomingObligations - cashBalance - expectedReceipts)

  return {
    revenue,
    expenses,
    profit: revenue - expenses,
    cashBalance,
    outstanding,
    overdue,
    upcomingObligations,
    expectedReceipts,
    projectedShortage,
    potentialRecovery: 15000,
  }
}

export const formatINR = (amount: number): string =>
  new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(amount)

export const getCustomerName = (data: DemoData, customerId: string): string =>
  data.customers.find((customer) => customer.id === customerId)?.name ?? 'Unknown customer'

export const getDaysPastDue = (dueAt: string): number =>
  Math.max(0, Math.floor((Date.parse(`${DEMO_AS_OF_DATE}T12:00:00`) - Date.parse(`${dueAt}T12:00:00`)) / 86400000))

export type ReportPeriod = 'Demo period' | 'December 2026' | 'November 2026' | 'Last 90 days'

export const getPeriodSummary = (data: DemoData, period: ReportPeriod): Pick<FinancialSummary, 'revenue' | 'expenses' | 'profit'> => {
  const monthPrefix = period === 'December 2026' ? '2026-12' : period === 'November 2026' ? '2026-11' : null
  const isInPeriod = (date: string) => {
    if (monthPrefix) return date.startsWith(monthPrefix)
    if (period === 'Last 90 days') return date >= '2026-10-01' && date <= '2026-12-31'
    return true
  }
  const revenue = data.payments
    .filter((payment) => payment.status === 'Settled' && isInPeriod(payment.date))
    .reduce((total, payment) => total + payment.amount, 0)
  const expenses = data.expenses
    .filter((expense) => expense.status === 'Paid' && isInPeriod(expense.dueAt))
    .reduce((total, expense) => total + expense.amount, 0)
  return { revenue, expenses, profit: revenue - expenses }
}

export const getSettledByMethod = (payments: Payment[]): { name: string; value: number }[] => {
  const methods: Payment['method'][] = ['UPI', 'Card', 'Cash', 'Bank transfer']
  const total = payments.filter((payment) => payment.status === 'Settled').reduce((sum, payment) => sum + payment.amount, 0)
  return methods.map((name) => {
    const amount = payments
      .filter((payment) => payment.status === 'Settled' && payment.method === name)
      .reduce((sum, payment) => sum + payment.amount, 0)
    return { name, value: total === 0 ? 0 : Math.round((amount / total) * 100) }
  })
}

export const getMonthlyFlow = (payments: Payment[], expenses: Expense[]) => {
  const months = [
    { month: 'Jul', key: '2026-07' }, { month: 'Aug', key: '2026-08' },
    { month: 'Sep', key: '2026-09' }, { month: 'Oct', key: '2026-10' },
    { month: 'Nov', key: '2026-11' }, { month: 'Dec', key: '2026-12' },
  ]
  return months.map(({ month, key }) => ({
    month,
    income: payments.filter((payment) => payment.status === 'Settled' && payment.date.startsWith(key)).reduce((sum, item) => sum + item.amount, 0),
    expenses: expenses.filter((expense) => expense.dueAt.startsWith(key)).reduce((sum, item) => sum + item.amount, 0),
  }))
}
