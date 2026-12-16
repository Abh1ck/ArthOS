import { money } from '../services/api'
import { PageHeader } from './shared'
import { Records, type LedgerRow } from './workspace'
export function TransactionsPage() {
  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="TRANSACTIONS"
        title="Your payment ledger."
        subtitle="Synthetic transactions · Search by reference or description."
      />
      <Records<LedgerRow>
        title="Transactions"
        path="/transactions"
        filters={[
          ['status', ['successful', 'pending', 'failed', 'refunded']],
          ['method', ['upi', 'cash', 'card', 'bank_transfer']],
          ['direction', ['incoming', 'outgoing']],
        ]}
        labels={['Date', 'Reference', 'Description', 'Method', 'Direction', 'Amount', 'Status']}
        row={(r) => [
          r.occurred_at.slice(0, 10),
          r.provider_reference,
          r.description,
          r.method,
          r.direction,
          money(r.amount_paise),
          r.status,
        ]}
      />
    </div>
  )
}
