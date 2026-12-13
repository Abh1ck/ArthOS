import { create } from 'zustand'
import { mockFinanceService } from '../services/mockFinanceService'
import { DEMO_AS_OF_DATE } from '../lib/finance'
import type { ApprovalStatus, DemoData, Invoice, Merchant, Payment } from '../types'

interface DemoStore {
  data: DemoData
  recordPayment: (invoiceId: string, amount: number) => boolean
  recordPromise: (invoiceId: string, promisedAt: string) => boolean
  addReceiptForReview: (filename: string) => void
  updateApproval: (id: string, status: ApprovalStatus) => void
  createApproval: (title: string, description: string, amount?: number) => void
  updateMerchant: (updates: Partial<Merchant>) => void
}

const nextStatus = (invoice: Invoice, amount: number): Invoice['status'] =>
  invoice.paidAmount + amount >= invoice.amount ? 'Paid' : invoice.status

export const useDemoStore = create<DemoStore>((set, get) => ({
  data: mockFinanceService.getDemoData(),
  recordPayment: (invoiceId, amount) => {
    const invoice = get().data.invoices.find((item) => item.id === invoiceId)
    if (!invoice || !Number.isFinite(amount) || amount <= 0) return false
    const remaining = invoice.amount - invoice.paidAmount
    if (remaining <= 0) return false
    const acceptedAmount = Math.min(amount, remaining)
    const paymentNumber = get().data.payments.length + 1
    const payment: Payment = {
      id: `PAY-DEMO-${String(paymentNumber).padStart(3, '0')}`,
      customerId: invoice.customerId,
      invoiceId,
      amount: acceptedAmount,
      date: new Date().toISOString().slice(0, 10),
      method: 'UPI',
      status: 'Settled',
      reference: 'DEMO-PREVIEW',
    }

    set(({ data }) => ({
      data: {
        ...data,
        invoices: data.invoices.map((item) => item.id === invoiceId
          ? { ...item, paidAmount: item.paidAmount + acceptedAmount, status: nextStatus(item, acceptedAmount) }
          : item),
        customers: data.customers.map((customer) => customer.id === invoice.customerId
          ? { ...customer, outstanding: Math.max(0, customer.outstanding - acceptedAmount), lastPayment: 'Just now' }
          : customer),
        payments: [payment, ...data.payments],
      },
    }))
    return true
  },
  recordPromise: (invoiceId, promisedAt) => {
    if (promisedAt < DEMO_AS_OF_DATE || !get().data.invoices.some((invoice) => invoice.id === invoiceId && invoice.status !== 'Paid')) return false
    set(({ data }) => ({
      data: {
        ...data,
        invoices: data.invoices.map((invoice) => invoice.id === invoiceId
          ? { ...invoice, status: 'Promise to pay', promisedAt }
          : invoice),
      },
    }))
    return true
  },
  addReceiptForReview: (filename) => set(({ data }) => ({
    data: {
      ...data,
      receipts: [{
        id: `RCPT-DEMO-${data.receipts.length + 1}`,
        filename,
        addedAt: 'Just now',
        status: 'Needs review',
        verification: 'Not verified',
      }, ...data.receipts],
    },
  })),
  updateApproval: (id, status) => set(({ data }) => ({
    data: {
      ...data,
      approvals: data.approvals.map((approval) => approval.id === id ? { ...approval, status } : approval),
    },
  })),
  createApproval: (title, description, amount) => set(({ data }) => ({
    data: {
      ...data,
      approvals: [{
        id: `APR-DEMO-${Date.now()}`,
        title,
        description,
        amount,
        createdAt: 'Just now',
        status: 'Pending',
      }, ...data.approvals],
    },
  })),
  updateMerchant: (updates) => set(({ data }) => ({
    data: { ...data, merchant: { ...data.merchant, ...updates } },
  })),
}))
