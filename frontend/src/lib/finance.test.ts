import { describe, expect, it } from 'vitest'
import { initialDemoData } from '../data/mockData'
import { formatINR, getFinancialSummary, getMonthlyFlow, getPeriodSummary, getSettledByMethod } from './finance'

describe('financial summary', () => {
  it('calculates the agreed cash-flow scenario without counting expected receipts twice', () => {
    const summary = getFinancialSummary(initialDemoData)

    expect(summary.cashBalance).toBe(50000)
    expect(summary.upcomingObligations).toBe(70000)
    expect(summary.expectedReceipts).toBe(12000)
    expect(summary.projectedShortage).toBe(8000)
    expect(summary.potentialRecovery).toBe(15000)
  })

  it('derives collected revenue, profit, open receivables and overdue balance from centralized records', () => {
    const summary = getFinancialSummary(initialDemoData)

    expect(summary.revenue).toBe(418500)
    expect(summary.expenses).toBe(318200)
    expect(summary.profit).toBe(summary.revenue - summary.expenses)
    expect(summary.outstanding).toBe(44600)
    expect(summary.overdue).toBe(34300)
  })

  it('formats Indian rupees using Indian digit grouping', () => {
    expect(formatINR(125000)).toBe('₹1,25,000')
  })

  it('updates period totals and payment mix from the shared ledger', () => {
    const december = getPeriodSummary(initialDemoData, 'December 2026')
    const mix = getSettledByMethod(initialDemoData.payments)
    const monthlyFlow = getMonthlyFlow(initialDemoData.payments, initialDemoData.expenses)

    expect(december.revenue).toBe(19700)
    expect(december.expenses).toBe(32200)
    expect(mix.reduce((total, item) => total + item.value, 0)).toBe(100)
    expect(monthlyFlow.find((item) => item.month === 'Dec')).toEqual({ month: 'Dec', income: 19700, expenses: 102200 })
  })
})
