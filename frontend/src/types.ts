export type Language = 'English' | 'Hindi' | 'Kannada'
export type InvoiceStatus = 'Overdue' | 'Due soon' | 'Paid' | 'Promise to pay'
export type PaymentStatus = 'Settled' | 'Processing' | 'Failed'
export type ApprovalStatus = 'Pending' | 'Approved' | 'Rejected'
export type ConversationRole = 'user' | 'assistant'

export interface ConversationMessage {
  id: string
  role: ConversationRole
  text: string
  createdAt: string
}

export interface DemoConversation {
  id: string
  title: string
  messages: ConversationMessage[]
  createdAt: string
  updatedAt: string
}

export interface ConversationService {
  list(): Promise<DemoConversation[]>
  save(conversation: DemoConversation): Promise<void>
  delete(id: string): Promise<void>
}

export interface Customer {
  id: string
  name: string
  phone: string
  outstanding: number
  lastPayment: string
}

export interface Invoice {
  id: string
  customerId: string
  amount: number
  paidAmount: number
  issuedAt: string
  dueAt: string
  status: InvoiceStatus
  promisedAt?: string
}

export interface Payment {
  id: string
  customerId: string
  invoiceId: string
  amount: number
  date: string
  method: 'UPI' | 'Card' | 'Cash' | 'Bank transfer'
  status: PaymentStatus
  reference: string
}

export interface Expense {
  id: string
  label: string
  category: string
  amount: number
  dueAt: string
  status: 'Paid' | 'Upcoming'
  supplierId: string
}

export interface Supplier {
  id: string
  name: string
  category: string
  phone: string
}

export interface Product {
  id: string
  name: string
  units: number
  revenue: number
  margin: number
}

export interface Settlement {
  id: string
  provider: string
  amount: number
  expectedAt: string
  status: 'Settled' | 'In transit' | 'Exception'
  reference: string
}

export interface Approval {
  id: string
  title: string
  description: string
  amount?: number
  createdAt: string
  status: ApprovalStatus
}

export interface AgentActivity {
  id: string
  agent: string
  action: string
  detail: string
  time: string
  status: 'Complete' | 'Needs approval' | 'Preview'
}

export interface ReceiptRecord {
  id: string
  filename: string
  addedAt: string
  status: string
  verification: 'Not verified'
}

export interface Merchant {
  name: string
  owner: string
  phone: string
  email: string
  address: string
  language: Language
}

export interface DemoData {
  merchant: Merchant
  customers: Customer[]
  invoices: Invoice[]
  payments: Payment[]
  expenses: Expense[]
  suppliers: Supplier[]
  products: Product[]
  settlements: Settlement[]
  receipts: ReceiptRecord[]
  approvals: Approval[]
  activities: AgentActivity[]
}

export interface FinancialSummary {
  revenue: number
  expenses: number
  profit: number
  cashBalance: number
  outstanding: number
  overdue: number
  upcomingObligations: number
  expectedReceipts: number
  projectedShortage: number
  potentialRecovery: number
}

export interface DemoFinanceService {
  getDemoData(): DemoData
  getFinancialSummary(data: DemoData): FinancialSummary
}
