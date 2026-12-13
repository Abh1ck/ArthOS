import { useMemo, useState } from 'react'
import { Search, X } from 'lucide-react'
import { Button, EmptyState, Panel, Status } from '../components/ui'
import { useDemoStore } from '../store/useDemoStore'
import { formatINR, getCustomerName } from '../lib/finance'
import { PageHeader } from './shared'
import { shortDate } from './pageUtils'

export function TransactionsPage() {
  const data = useDemoStore((state) => state.data)
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('All statuses')
  const [method, setMethod] = useState('All methods')
  const [page, setPage] = useState(1)
  const [selected, setSelected] = useState<string | null>(null)
  const perPage = 5
  const filtered = useMemo(() => data.payments.filter((payment) => {
    const text = `${payment.id} ${payment.reference} ${payment.invoiceId} ${getCustomerName(data, payment.customerId)}`.toLowerCase()
    return text.includes(search.toLowerCase()) && (status === 'All statuses' || payment.status === status) && (method === 'All methods' || payment.method === method)
  }), [data, search, status, method])
  const selectedPayment = data.payments.find((payment) => payment.id === selected)
  const paged = filtered.slice((page - 1) * perPage, page * perPage)
  const filterChanged = (fn: () => void) => { fn(); setPage(1) }
  return <div className="page-stack">
    <PageHeader eyebrow="TRANSACTIONS" title="Your payment ledger." subtitle="Search and review every synthetic transaction in one place." />
    <div className="synthetic-note"><span className="online-dot" /> Demo ledger · No live payment data</div>
    <Panel title="All transactions" action={<span className="muted-text">{filtered.length} records</span>}>
      <div className="filter-toolbar"><label className="search-field"><Search size={16} /><input aria-label="Search customer, reference or invoice" placeholder="Search customer, reference or invoice" value={search} onChange={(event) => filterChanged(() => setSearch(event.target.value))} /></label><select className="select-compact" aria-label="Filter by status" value={status} onChange={(event) => filterChanged(() => setStatus(event.target.value))}><option>All statuses</option><option>Settled</option><option>Processing</option><option>Failed</option></select><select className="select-compact" aria-label="Filter by method" value={method} onChange={(event) => filterChanged(() => setMethod(event.target.value))}><option>All methods</option><option>UPI</option><option>Card</option><option>Cash</option><option>Bank transfer</option></select></div>
      {paged.length ? <div className="table-scroll"><table><thead><tr><th>Transaction</th><th>Customer</th><th>Method</th><th>Date</th><th className="align-right">Amount</th><th>Status</th><th></th></tr></thead><tbody>{paged.map((item) => <tr key={item.id}><td><strong>{item.id}</strong><small>{item.reference}</small></td><td><strong>{getCustomerName(data, item.customerId)}</strong><small>{item.invoiceId}</small></td><td>{item.method}</td><td>{shortDate(item.date)}</td><td className="align-right amount">{formatINR(item.amount)}</td><td><Status>{item.status}</Status></td><td><button className="table-action" onClick={() => setSelected(item.id)}>Details</button></td></tr>)}</tbody></table></div> : <EmptyState title="No transactions found" detail="Try a different search or clear the selected filters." />}
      <div className="pagination"><span>Showing {filtered.length ? (page - 1) * perPage + 1 : 0}–{Math.min(page * perPage, filtered.length)} of {filtered.length}</span><div><Button variant="secondary" disabled={page === 1} onClick={() => setPage((value) => Math.max(1, value - 1))}>Previous</Button><span>Page {page} of {Math.max(1, Math.ceil(filtered.length / perPage))}</span><Button variant="secondary" disabled={page >= Math.ceil(filtered.length / perPage)} onClick={() => setPage((value) => value + 1)}>Next</Button></div></div>
    </Panel>
    {selectedPayment && <div className="dialog-backdrop" role="presentation" onClick={() => setSelected(null)}><section className="dialog" role="dialog" aria-modal="true" aria-labelledby="transaction-dialog-title" onClick={(event) => event.stopPropagation()}><button className="dialog-close" onClick={() => setSelected(null)} aria-label="Close dialog"><X size={18} /></button><div className="eyebrow">TRANSACTION DETAIL · DEMO</div><h2 id="transaction-dialog-title">{selectedPayment.id}</h2><p>All details below are from synthetic records.</p><div className="extraction-fields"><div><span>Customer</span><b>{getCustomerName(data, selectedPayment.customerId)}</b></div><div><span>Amount</span><b>{formatINR(selectedPayment.amount)}</b></div><div><span>Method</span><b>{selectedPayment.method}</b></div><div><span>Reference</span><b>{selectedPayment.reference}</b></div><div><span>Invoice</span><b>{selectedPayment.invoiceId}</b></div><div><span>Status</span><b>{selectedPayment.status}</b></div></div></section></div>}
  </div>
}
