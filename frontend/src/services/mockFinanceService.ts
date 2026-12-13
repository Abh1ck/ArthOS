import { initialDemoData } from '../data/mockData'
import { getFinancialSummary } from '../lib/finance'
import type { DemoData, DemoFinanceService } from '../types'

export const mockFinanceService: DemoFinanceService = {
  getDemoData: () => structuredClone(initialDemoData),
  getFinancialSummary,
}

export type { DemoData }
