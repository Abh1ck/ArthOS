import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import {
  ArrowDownToLine, ArrowRight, AudioLines, Check, CheckCircle2,
  CircleAlert, Clock3, FileImage, Headphones, Languages, Mic, Paperclip, Pause,
  Play, Plus, Search, Send, ShieldCheck, Sparkles, Upload, X,
} from 'lucide-react'
import { CashFlowChart, PaymentMethodBars, PaymentMixChart, RevenueBars } from './components/Charts'
import { Button, EmptyState, Metric, Panel, Status } from './components/ui'
import { initialDemoData } from './data/mockData'
import { useDemoStore } from './store/useDemoStore'
import { DEMO_AS_OF_DATE, formatINR, getCustomerName, getDaysPastDue, getFinancialSummary, getPeriodSummary, type ReportPeriod } from './lib/finance'
import type { Language } from './types'

const shortDate = (date: string) => new Date(`${date}T12:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })
const titleEyebrow = (text: string) => <div className="eyebrow">{text}</div>

export function LandingPage() {
  const demoSummary = getFinancialSummary(initialDemoData)
  return <div className="landing">
    <header className="landing-nav"><Link to="/" className="brand brand-link"><span className="brand-mark"><Sparkles size={18} /></span><strong>ArthOS</strong></Link><span className="demo-pill"><span className="online-dot" />Interactive prototype</span><Link to="/login" className="button button-primary">Open demo <ArrowRight size={15} /></Link></header>
    <section className="landing-hero">
      {titleEyebrow('THE AUTONOMOUS FINANCIAL EMPLOYEE')}
      <h1>More clarity for your<br /><span>business finances.</span></h1>
      <p>One calm, connected workspace to understand your cash flow, stay on top of payments, and make better decisions for your business.</p>
      <div className="landing-actions"><Link to="/login" className="button button-primary">Explore the demo <ArrowRight size={16} /></Link><a href="#agents" className="button button-secondary">Meet your AI team</a></div>
      <div className="landing-note"><CheckCircle2 size={15} /> Built for Indian small businesses <span>·</span> Demo data only, no live payments</div>
    </section>
    <section className="landing-preview">
      <div className="preview-topbar"><span className="brand-mark"><Sparkles size={15} /></span><strong>Sharma Electronics</strong><span>Overview</span><span className="preview-status">● Demo workspace</span></div>
      <div className="preview-metrics"><div><small>Revenue collected · demo period</small><strong>{formatINR(demoSummary.revenue)}</strong><span>From synthetic ledger records</span></div><div><small>Cash balance</small><strong>{formatINR(demoSummary.cashBalance)}</strong><span>Based on demo scenario</span></div><div><small>Outstanding dues</small><strong>{formatINR(demoSummary.outstanding)}</strong><span>Across {initialDemoData.customers.length} customers</span></div></div>
      <div className="preview-chart"><div><strong>Cash flow</strong><span>Income and expenses · last 6 months</span><CashFlowChart payments={initialDemoData.payments} expenses={initialDemoData.expenses} /></div><div className="preview-side"><div className="preview-alert">Cash flow attention <strong>Projected gap of {formatINR(demoSummary.projectedShortage)}</strong><span>Expected receipts included once</span></div><div className="preview-alert preview-action">Recovery opportunity <strong>{formatINR(demoSummary.potentialRecovery)} identified</strong><span>Review suggested actions</span></div></div></div>
    </section>
    <section id="agents" className="agents-section">
      {titleEyebrow('A PRACTICAL AI TEAM')}
      <h2>Six specialists. One clearer view.</h2><p>Designed to support the daily financial work that keeps a small business moving.</p>
      <div className="agent-grid">{[
        ['Finance Manager', 'Cash flow, expenses and upcoming obligations.'],
        ['Payment Recovery', 'Prioritize dues and prepare thoughtful reminders.'],
        ['Payment Reconciliation', 'Bring invoices, payments and settlements together.'],
        ['Payment Security', 'Review receipt details and flag items for human review.'],
        ['Business Growth Advisor', 'Surface sales, margin and product trends.'],
        ['Multilingual Voice Assistant', 'A future voice interface in English, Hindi and Kannada.'],
      ].map(([name, text], index) => <article className="agent-card" key={name}><span className="agent-number">0{index + 1}</span><h3>{name}</h3><p>{text}</p></article>)}</div>
    </section>
    <footer className="landing-footer"><span>ArthOS · Index Zero</span><span>Frontend prototype · Simulated data and actions</span></footer>
  </div>
}

export function LoginPage() {
  const navigate = useNavigate()
  const [language, setLanguage] = useState<Language>('English')
  const [name, setName] = useState('Rajesh Sharma')
  return <div className="auth-page"><div className="auth-brand"><Link to="/" className="brand brand-link"><span className="brand-mark"><Sparkles size={18} /></span><strong>ArthOS</strong></Link></div><section className="auth-card">
    <div className="eyebrow">DEMO WORKSPACE</div><h1>Welcome to your<br />financial workspace.</h1><p>Sign in is simulated for this frontend preview. No account or credentials are required.</p>
    <label className="field-label">Merchant owner<input value={name} onChange={(event) => setName(event.target.value)} /></label>
    <label className="field-label">Preferred language<select value={language} onChange={(event) => setLanguage(event.target.value as Language)}><option>English</option><option>Hindi</option><option>Kannada</option></select></label>
    <Button className="auth-submit" onClick={() => { localStorage.setItem('arthos-demo-language', language); navigate('/onboarding') }}>Continue with demo <ArrowRight size={16} /></Button>
    <div className="auth-demo-note"><CircleAlert size={15} /> This is a clearly labelled demo login. No personal data is saved.</div>
    <Link className="auth-back" to="/">Back to product overview</Link>
    <span className="sr-only">Welcome, {name}</span>
  </section></div>
}

export function OnboardingPage() {
  const navigate = useNavigate()
  const merchant = useDemoStore((state) => state.data.merchant)
  const updateMerchant = useDemoStore((state) => state.updateMerchant)
  const savedLanguage = localStorage.getItem('arthos-demo-language')
  const [language, setLanguage] = useState<Language>(savedLanguage === 'Hindi' || savedLanguage === 'Kannada' ? savedLanguage : 'English')
  const [business, setBusiness] = useState(merchant.name)
  const [owner, setOwner] = useState(merchant.owner)
  return <div className="auth-page"><div className="auth-brand"><Link to="/" className="brand brand-link"><span className="brand-mark"><Sparkles size={18} /></span><strong>ArthOS</strong></Link></div><section className="auth-card">
    <div className="eyebrow">SET UP YOUR DEMO</div><h1>A workspace that<br />feels like yours.</h1><p>Review the fictional merchant profile used across this prototype.</p>
    <label className="field-label">Business name<input value={business} onChange={(event) => setBusiness(event.target.value)} /></label><label className="field-label">Owner name<input value={owner} onChange={(event) => setOwner(event.target.value)} /></label><label className="field-label">Assistant language<select value={language} onChange={(event) => setLanguage(event.target.value as Language)}><option>English</option><option>Hindi</option><option>Kannada</option></select></label>
    <Button className="auth-submit" onClick={() => { if (!business.trim() || !owner.trim()) { toast.error('Business and owner name are required'); return } updateMerchant({ name: business.trim(), owner: owner.trim(), language }); toast.success('Demo workspace ready'); navigate('/dashboard') }}>Launch dashboard <ArrowRight size={16} /></Button>
    <div className="auth-demo-note"><CircleAlert size={15} /> Your edits are local to this screen; centralized mock records are synthetic.</div>
  </section></div>
}

export function DashboardPage() {
  const data = useDemoStore((state) => state.data)
  const summary = getFinancialSummary(data)
  const [period, setPeriod] = useState<ReportPeriod>('Demo period')
  const [cashMonths, setCashMonths] = useState<3 | 6>(6)
  const periodSummary = getPeriodSummary(data, period)
  const recent = data.payments.slice(0, 5)
  const overdueCount = data.invoices.filter((invoice) => invoice.status !== 'Paid' && invoice.dueAt < DEMO_AS_OF_DATE).length
  const settlementExceptions = data.settlements.filter((settlement) => settlement.status === 'Exception')
  const exceptionTotal = settlementExceptions.reduce((sum, settlement) => sum + settlement.amount, 0)
  const ownerFirstName = data.merchant.owner.trim().split(/\s+/)[0] || 'there'
  const customerById = (id: string) => getCustomerName(data, id)
  return <div className="page-stack">
    <div className="page-heading"><div><div className="eyebrow">SUNDAY, 13 DECEMBER 2026</div><h1>Good morning, {ownerFirstName}</h1><p>Here’s the financial pulse of your business today.</p></div><div className="heading-actions"><select className="select-compact" aria-label="Reporting period" value={period} onChange={(event) => setPeriod(event.target.value as ReportPeriod)}><option>Demo period</option><option>December 2026</option><option>November 2026</option><option>Last 90 days</option></select><Link to="/reports" className="button button-secondary"><ArrowDownToLine size={15} /> Reports</Link></div></div>
    <div className="synthetic-note"><span className="online-dot" /> Synthetic merchant data · Demo scenario · Figures are illustrative</div>
    <div className="metric-grid">
      <Metric label="Revenue collected" value={periodSummary.revenue} note={period} />
      <Metric label="Net profit" value={periodSummary.profit} note={period} />
      <Metric label="Cash balance" value={summary.cashBalance} note="demo scenario" />
      <Metric label="Outstanding dues" value={summary.outstanding} tone="warning" note={`${data.customers.length} customers`} />
    </div>
    <div className="dashboard-main-grid">
      <Panel title="Cash flow" action={<select className="select-compact" aria-label="Cash flow period" value={cashMonths} onChange={(event) => setCashMonths(Number(event.target.value) as 3 | 6)}><option value={6}>Last 6 months</option><option value={3}>Last 3 months</option></select>}>
        <div className="chart-legend"><span><i className="legend-green" />Income</span><span><i className="legend-gray" />Expenses</span><span className="chart-caption">Monthly · INR</span></div><CashFlowChart payments={data.payments} expenses={data.expenses} months={cashMonths} />
      </Panel>
      <Panel title="Payment mix" action={<Link className="text-link" to="/transactions">View ledger <ArrowRight size={13} /></Link>}><PaymentMixChart payments={data.payments} /><div className="mix-footnote">Settled synthetic payments · by transaction method</div></Panel>
    </div>
    <div className="dashboard-lower-grid">
      <Panel title="Recent transactions" action={<Link className="text-link" to="/transactions">All transactions <ArrowRight size={13} /></Link>}>
        <div className="table-scroll"><table><thead><tr><th>Customer</th><th>Reference</th><th>Method</th><th>Date</th><th className="align-right">Amount</th><th>Status</th></tr></thead><tbody>{recent.map((payment) => <tr key={payment.id}><td><strong>{customerById(payment.customerId)}</strong><small>{payment.invoiceId}</small></td><td className="mono">{payment.reference}</td><td>{payment.method}</td><td>{shortDate(payment.date)}</td><td className="align-right amount">{formatINR(payment.amount)}</td><td><Status>{payment.status}</Status></td></tr>)}</tbody></table></div>
      </Panel>
      <Panel title="Needs your attention" action={<Link className="text-link" to="/approvals">Review all <ArrowRight size={13} /></Link>}>
        <div className="action-list"><div className="action-item"><span className="action-icon amber"><CircleAlert size={16} /></span><div><strong>Cash flow gap ahead</strong><p>{formatINR(summary.projectedShortage)} projected shortfall in this scenario</p><Link to="/finance">View forecast <ArrowRight size={12} /></Link></div></div><div className="action-item"><span className="action-icon green"><CircleDollarSignSmall /></span><div><strong>Recovery opportunity</strong><p>{formatINR(summary.potentialRecovery)} potential across {overdueCount} overdue invoices</p><Link to="/recovery">Review priorities <ArrowRight size={12} /></Link></div></div><div className="action-item"><span className="action-icon blue"><FileImage size={16} /></span><div><strong>{settlementExceptions.length} settlement {settlementExceptions.length === 1 ? 'needs' : 'need'} review</strong><p>{formatINR(exceptionTotal)} in synthetic exceptions</p><Link to="/reconciliation">Open reconciliation <ArrowRight size={12} /></Link></div></div></div>
      </Panel>
    </div>
    <Panel title="Your AI team" action={<Link to="/assistant" className="text-link">Ask ArthOS <ArrowRight size={13} /></Link>}><div className="activity-feed">{data.activities.slice(0, 3).map((activity) => <div className="activity-row" key={activity.id}><span className="activity-dot" /><div><strong>{activity.action}</strong><p>{activity.detail}</p></div><small>{activity.time}</small><Status>{activity.status}</Status></div>)}</div></Panel>
  </div>
}

function CircleDollarSignSmall() { return <span aria-hidden="true">₹</span> }

const suggestedPrompts = ['How much cash will I have next week?', 'Which customers should I follow up with?', 'Summarize my payment mix', 'What needs my attention today?']

export function AssistantPage() {
  const [messages, setMessages] = useState<{ role: 'user' | 'assistant'; text: string }[]>([])
  const [input, setInput] = useState('')
  const [attachment, setAttachment] = useState('')
  const [voiceOn, setVoiceOn] = useState(false)
  const [historyOpen, setHistoryOpen] = useState(false)
  const fileInput = useRef<HTMLInputElement>(null)
  const data = useDemoStore((state) => state.data)
  const createApproval = useDemoStore((state) => state.createApproval)
  const summary = getFinancialSummary(data)
  const reminderInvoice = data.invoices.find((invoice) => invoice.status === 'Overdue')
  const reminderCustomer = reminderInvoice ? getCustomerName(data, reminderInvoice.customerId) : 'your customer'
  const reminderAmount = reminderInvoice ? reminderInvoice.amount - reminderInvoice.paidAmount : 0
  const submit = (text = input) => {
    if (!text.trim()) return
    setMessages((items) => [...items, { role: 'user', text }, { role: 'assistant', text: `Demo preview: based on synthetic records, cash balance is ${formatINR(summary.cashBalance)}, upcoming obligations are ${formatINR(summary.upcomingObligations)}, and expected receipts of ${formatINR(summary.expectedReceipts)} are counted once. That leaves a projected ${formatINR(summary.projectedShortage)} gap. Potential recovery is ${formatINR(summary.potentialRecovery)}. No live AI service was contacted.` }])
    setInput('')
  }
  return <div className="assistant-page">
    <div className="assistant-toolbar"><div><span className="assistant-state" /><span>ArthOS Assistant</span><span className="preview-tag">DEMO PREVIEW</span></div><div className="assistant-toolbar-actions"><div className="history-menu-wrap"><button className="button button-secondary" aria-expanded={historyOpen} onClick={() => setHistoryOpen((open) => !open)}>History <Clock3 size={13} /></button>{historyOpen && <div className="history-popover"><strong>Recent conversations</strong><button onClick={() => { setMessages([{ role: 'user', text: 'What needs my attention today?' }, { role: 'assistant', text: 'Demo preview: you have a projected cash flow gap and a settlement exception to review.' }]); setHistoryOpen(false) }}>Today · Cash flow outlook</button><button onClick={() => { setMessages([{ role: 'user', text: 'Which payments are due this week?' }, { role: 'assistant', text: 'Demo preview: your synthetic workspace has upcoming invoice balances. Visit Payment Recovery to review priorities.' }]); setHistoryOpen(false) }}>Yesterday · Payments due this week</button></div>}</div><button className="button button-secondary" onClick={() => setMessages([])}>New conversation <Plus size={14} /></button></div></div>
    <div className={`assistant-body ${messages.length ? 'has-messages' : ''}`}>
      {messages.length === 0 ?       <div className="assistant-welcome"><div className="assistant-symbol"><Sparkles size={22} /></div><div className="eyebrow">YOUR FINANCIAL EMPLOYEE</div><h1>Good morning, {data.merchant.owner.trim().split(/\s+/)[0] || 'there'}.</h1><p>What would you like to understand about your business today?</p><div className="prompt-grid">{suggestedPrompts.map((prompt) => <button key={prompt} onClick={() => submit(prompt)}>{prompt}<ArrowRight size={14} /></button>)}</div></div> : <div className="message-list" aria-live="polite">{messages.map((message, index) => <div className={`chat-message ${message.role}`} key={`${index}-${message.role}`}><span className="chat-avatar">{message.role === 'assistant' ? <Sparkles size={15} /> : 'RS'}</span><div><span className="chat-role">{message.role === 'assistant' ? 'ArthOS · Demo preview' : 'You'}</span><p>{message.text}</p>{message.role === 'assistant' && index === messages.length - 1 && <><div className="agent-timeline"><strong>Agent activity · simulated</strong><div><span className="timeline-check"><Check size={11} /></span><span><b>Finance Manager</b><small>Reviewed cash and upcoming obligations</small></span><Status>Preview</Status></div><div><span className="timeline-check"><Check size={11} /></span><span><b>Payment Recovery</b><small>Identified potential recovery opportunities</small></span><Status>Preview</Status></div></div><div className="result-inline"><strong>Cash forecast result</strong><span>{formatINR(summary.projectedShortage)} projected gap</span><small>{formatINR(summary.expectedReceipts)} expected receipts counted once · synthetic data</small></div><div className="assistant-approval-card"><div><strong>Suggested action · approval required</strong><p>Prepare a reminder draft for {reminderCustomer}. No message will be sent.</p></div><Button variant="secondary" disabled={!reminderInvoice} onClick={() => { if (!reminderInvoice) return; createApproval('Send payment reminder', `Assistant draft for ${reminderCustomer} · ${reminderInvoice.id} · simulated preview`, reminderAmount); toast.success('Draft added to Approval Center; no message sent') }}>Add for approval</Button></div></>}</div></div>)}</div>}
      <div className="assistant-composer-wrap"><div className="assistant-capabilities"><span><Sparkles size={13} /> Demo preview</span><span><Clock3 size={13} /> {data.activities.length} recent agent activities</span><span><Languages size={13} /> English</span></div><div className="assistant-composer">
        {attachment && <div className="attachment-chip"><FileImage size={14} />{attachment}<button onClick={() => setAttachment('')} aria-label="Remove attachment"><X size={13} /></button></div>}
        <textarea value={input} onChange={(event) => setInput(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); submit() } }} placeholder="Ask anything about your finances..." rows={2} aria-label="Message ArthOS" />
        <div className="composer-controls"><div><input ref={fileInput} className="visually-hidden" type="file" accept="image/*,.pdf,.csv" onChange={(event) => setAttachment(event.target.files?.[0]?.name ?? '')} /><button className="icon-button" onClick={() => fileInput.current?.click()} aria-label="Attach file"><Paperclip size={17} /></button><button className={`icon-button ${voiceOn ? 'control-active' : ''}`} onClick={() => { setVoiceOn(!voiceOn); toast.info('Voice services are unavailable in this demo') }} aria-label="Voice input unavailable"><Mic size={17} /></button><span className="language-control"><Languages size={14} /><select aria-label="Assistant language"><option>English</option><option>Hindi</option><option>Kannada</option></select></span></div><button className="send-button" onClick={() => submit()} aria-label="Send message" disabled={!input.trim()}><Send size={16} /></button></div>
      </div><div className="composer-disclaimer">Demo preview only. Assistant responses are simulated; no external AI or speech service is connected.</div></div>
    </div>
  </div>
}

export function FinancePage() {
  const data = useDemoStore((state) => state.data)
  const summary = getFinancialSummary(data)
  return <div className="page-stack">
    <PageHeader eyebrow="FINANCE MANAGER" title="Know where you stand." subtitle="A clear view of income, costs and the cash ahead." />
    <div className="synthetic-note"><span className="online-dot" /> Synthetic demo records · Forecast is illustrative, not financial advice</div>
    <div className="metric-grid metric-grid-3"><Metric label="Revenue collected" value={summary.revenue} note="Demo records" /><Metric label="Recorded expenses" value={summary.expenses} note="Paid expenses" /><Metric label="Net profit (demo)" value={summary.profit} note="Revenue minus paid expenses" /></div>
    <div className="dashboard-main-grid"><Panel title="Cash flow forecast" action={<span className="forecast-label">3 months · Illustrative</span>}><div className="chart-legend"><span><i className="legend-green" />Income</span><span><i className="legend-gray" />Expenses</span></div><CashFlowChart forecast /></Panel><Panel title="Cash position"><div className="cash-summary"><span>Current cash balance</span><strong>{formatINR(summary.cashBalance)}</strong><small>Scenario assumptions, not a connected bank balance.</small><div className="cash-equation"><span>Upcoming obligations</span><strong>− {formatINR(summary.upcomingObligations)}</strong><span>Expected receipts (counted once)</span><strong>+ {formatINR(summary.expectedReceipts)}</strong><div><b>Projected shortage</b><b className="negative">{formatINR(summary.projectedShortage)}</b></div></div></div></Panel></div>
    <div className="dashboard-lower-grid"><Panel title="Upcoming obligations" action={<span className="amount">{formatINR(summary.upcomingObligations)} total</span>}><ObligationsList /></Panel><Panel title="Cash flow attention"><div className="alert-card"><span className="action-icon amber"><CircleAlert size={17} /></span><div><strong>Projected shortfall of {formatINR(summary.projectedShortage)}</strong><p>Upcoming obligations total {formatINR(summary.upcomingObligations)}. Expected receipts of {formatINR(summary.expectedReceipts)} are included once in this scenario.</p><Link className="text-link" to="/recovery">Review potential recovery of {formatINR(summary.potentialRecovery)} <ArrowRight size={13} /></Link></div></div></Panel></div>
  </div>
}

function ObligationsList() {
  const data = useDemoStore((state) => state.data)
  return <div className="simple-list">{data.expenses.filter((item) => item.status === 'Upcoming').map((item) => <div key={item.id}><span><strong>{item.label}</strong><small>{shortDate(item.dueAt)} · {item.category}</small></span><b>{formatINR(item.amount)}</b></div>)}</div>
}

export function RecoveryPage() {
  const data = useDemoStore((state) => state.data)
  const [filter, setFilter] = useState('All')
  const [selected, setSelected] = useState<string | null>(null)
  const [amount, setAmount] = useState('1000')
  const [promiseDate, setPromiseDate] = useState('2026-12-18')
  const createApproval = useDemoStore((state) => state.createApproval)
  const recordPayment = useDemoStore((state) => state.recordPayment)
  const recordPromise = useDemoStore((state) => state.recordPromise)
  const summary = getFinancialSummary(data)
  const invoices = data.invoices.filter((invoice) => invoice.status !== 'Paid' && (filter === 'All' || invoice.status === filter))
  const invoice = data.invoices.find((item) => item.id === selected)
  const reminderInvoice = data.invoices.find((item) => item.status === 'Overdue')
  const reminderAmount = reminderInvoice ? reminderInvoice.amount - reminderInvoice.paidAmount : 0
  return <div className="page-stack">
    <PageHeader eyebrow="PAYMENT RECOVERY" title="Bring dues back in view." subtitle="Prioritized follow-ups and draft reminders, ready for your review." />
    <div className="synthetic-note"><span className="online-dot" /> Suggested priorities are based on synthetic records. No messages will be sent.</div>
    <div className="metric-grid metric-grid-3"><Metric label="Total outstanding" value={summary.outstanding} note="Across open invoices" /><Metric label="Overdue" value={summary.overdue} tone="warning" note="Needs follow-up" /><Metric label="Potential recovery" value={summary.potentialRecovery} note="Illustrative estimate" /></div>
    <Panel title="Recovery priorities" action={<select className="select-compact" value={filter} onChange={(event) => setFilter(event.target.value)} aria-label="Filter recovery status"><option>All</option><option>Overdue</option><option>Due soon</option><option>Promise to pay</option></select>}>
      {invoices.length ? <div className="table-scroll"><table><thead><tr><th>Customer / invoice</th><th>Due date</th><th>Days overdue</th><th>Promise</th><th className="align-right">Due amount</th><th>Status</th><th>Suggested action</th></tr></thead><tbody>{invoices.map((item) => <tr key={item.id}><td><strong>{getCustomerName(data, item.customerId)}</strong><small>{item.id}</small></td><td>{shortDate(item.dueAt)}</td><td>{item.status !== 'Paid' && item.dueAt < DEMO_AS_OF_DATE ? `${getDaysPastDue(item.dueAt)} days` : '—'}</td><td>{item.promisedAt ? shortDate(item.promisedAt) : '—'}</td><td className="align-right amount">{formatINR(item.amount - item.paidAmount)}</td><td><Status>{item.status}</Status></td><td><button className="table-action" onClick={() => { setSelected(item.id); setAmount(String(Math.min(1000, item.amount - item.paidAmount))) }}>Review draft</button></td></tr>)}</tbody></table></div> : <EmptyState title="No invoices match this filter" detail="Try another status to see demo records." />}
    </Panel>
    <div className="dashboard-lower-grid"><Panel title="Reminder draft · preview only">{reminderInvoice ? <div className="reminder-draft"><div className="draft-label"><span>Draft message</span><Status>Not sent</Status></div><p>Hello {getCustomerName(data, reminderInvoice.customerId)}, a friendly reminder that invoice {reminderInvoice.id} has an outstanding balance of {formatINR(reminderAmount)}. Please let us know if you need any help. Thank you — {data.merchant.name}</p><div className="draft-footer"><span>SMS / WhatsApp · Simulated preview</span><Button variant="secondary" onClick={() => { createApproval('Send payment reminder', `Draft reminder for ${getCustomerName(data, reminderInvoice.customerId)} · ${reminderInvoice.id} · simulated preview`, reminderAmount); toast.success('Reminder draft added to approvals; it was not sent') }}>Add for approval</Button></div></div> : <EmptyState title="No overdue invoices" detail="There are no reminder drafts to prepare right now." />}</Panel><Panel title="Recorded payment promises"><div className="simple-list">{data.invoices.filter((item) => item.promisedAt).map((item) => <div key={item.id}><span><strong>{getCustomerName(data, item.customerId)}</strong><small>{item.id} · due {shortDate(item.dueAt)}</small></span><Status>{item.promisedAt ? shortDate(item.promisedAt) : 'Promise to pay'}</Status></div>)}</div>{!data.invoices.some((item) => item.promisedAt) && <EmptyState title="No payment promises recorded" detail="Record a customer promise from an invoice review." />}</Panel></div>
    {selected && invoice && <div className="dialog-backdrop" role="presentation" onClick={() => setSelected(null)}><section className="dialog" role="dialog" aria-modal="true" aria-labelledby="recovery-dialog-title" onClick={(event) => event.stopPropagation()}><button className="dialog-close" onClick={() => setSelected(null)} aria-label="Close dialog"><X size={18} /></button><div className="eyebrow">SIMULATED ACTIONS</div><h2 id="recovery-dialog-title">Review payment follow-up</h2><p>{getCustomerName(data, invoice.customerId)} · {invoice.id} · balance {formatINR(invoice.amount - invoice.paidAmount)}</p><div className="dialog-preview">Reminder draft only. ArthOS will not contact this customer from the frontend prototype.</div><label className="field-label">Record a customer payment promise<input type="date" value={promiseDate} onChange={(event) => setPromiseDate(event.target.value)} /></label><label className="field-label">Record a simulated partial payment<input type="number" min="1" max={invoice.amount - invoice.paidAmount} value={amount} onChange={(event) => setAmount(event.target.value)} /></label><div className="dialog-actions"><Button variant="secondary" onClick={() => setSelected(null)}>Cancel</Button><Button variant="secondary" onClick={() => { createApproval('Send payment reminder', `Draft reminder for ${getCustomerName(data, invoice.customerId)} · ${invoice.id}`, invoice.amount - invoice.paidAmount); toast.success('Reminder draft added to Approval Center; no message sent') }}>Add reminder for approval</Button><Button variant="secondary" onClick={() => { const recorded = recordPromise(invoice.id, promiseDate); if (!recorded) { toast.error('Choose a valid promise date'); return } toast.success('Payment promise recorded in the demo ledger'); setSelected(null) }}>Record promise</Button><Button onClick={() => { const recorded = recordPayment(invoice.id, Number(amount)); if (!recorded) { toast.error('Enter a valid payment amount greater than zero'); return } toast.success('Simulated payment added to shared demo ledger'); setSelected(null) }}>Record demo payment</Button></div></section></div>}
  </div>
}

export function ReconciliationPage() {
  const data = useDemoStore((state) => state.data)
  const [tab, setTab] = useState('All items')
  const [reviewed, setReviewed] = useState<string[]>([])
  const [matchConfirmed, setMatchConfirmed] = useState(false)
  const visible = data.settlements.filter((item) => tab === 'All items' || item.status === tab)
  const matchedCount = data.settlements.filter((item) => item.status !== 'Exception').length
  const inTransitTotal = data.settlements.filter((item) => item.status === 'In transit').reduce((sum, item) => sum + item.amount, 0)
  const exceptions = data.settlements.filter((item) => item.status === 'Exception')
  const exceptionTotal = exceptions.reduce((sum, item) => sum + item.amount, 0)
  const suggestedPayment = data.payments.find((item) => item.status === 'Settled')
  const suggestedInvoice = suggestedPayment && data.invoices.find((item) => item.id === suggestedPayment.invoiceId)
  return <div className="page-stack">
    <PageHeader eyebrow="PAYMENT RECONCILIATION" title="Make every payment add up." subtitle="Review invoice matches, settlement timing and exceptions in one place." />
    <div className="synthetic-note"><span className="online-dot" /> Synthetic settlement records · Match suggestions are illustrative</div>
    <div className="metric-grid metric-grid-3"><Metric label="Matched settlements" value={`${matchedCount} / ${data.settlements.length}`} note="No exception state" /><Metric label="In-transit settlements" value={inTransitTotal} note="Expected over next 3 days" /><Metric label="Exceptions" value={exceptionTotal} tone="warning" note={`${data.settlements.filter((item) => item.status === 'Exception').length} item(s) to review`} /></div>
    <Panel title="Settlement activity" action={<Button variant="secondary" onClick={() => toast.info('Settlement sync is unavailable in this demo')}>Sync settlements</Button>}>
      <div className="tabs" role="tablist">{['All items', 'Settled', 'In transit', 'Exception'].map((item) => <button role="tab" aria-selected={tab === item} className={tab === item ? 'tab-active' : ''} key={item} onClick={() => setTab(item)}>{item}</button>)}</div>
      <div className="table-scroll"><table><thead><tr><th>Provider / reference</th><th>Expected date</th><th className="align-right">Amount</th><th>Settlement status</th><th>Match status</th><th>Action</th></tr></thead><tbody>{visible.map((item) => <tr key={item.id}><td><strong>{item.provider}</strong><small className="mono">{item.reference}</small></td><td>{shortDate(item.expectedAt)}</td><td className="align-right amount">{formatINR(item.amount)}</td><td><Status>{item.status}</Status></td><td>{item.status === 'Exception' ? <Status>Unmatched</Status> : <Status>Matched</Status>}</td><td>{item.status === 'Exception' && <button className="table-action" onClick={() => { setReviewed((list) => [...new Set([...list, item.id])]); toast.success('Marked reviewed locally') }}>{reviewed.includes(item.id) ? 'Reviewed' : 'Review exception'}</button>}</td></tr>)}</tbody></table></div>
      <div className="table-footnote">No bank or payment provider is connected. Settlement sync is unavailable.</div>
    </Panel>
    <div className="dashboard-lower-grid"><Panel title="Invoice match suggestions">{suggestedPayment && suggestedInvoice ? <div className="match-card"><div className="match-check"><Check size={16} /></div><div><strong>{suggestedInvoice.id} · {getCustomerName(data, suggestedPayment.customerId)}</strong><p>{suggestedPayment.method} payment {suggestedPayment.id} · Amount match: {formatINR(suggestedPayment.amount)}</p><small>{matchConfirmed ? 'Confirmed locally · synthetic records unchanged' : 'Suggested match · review before confirming'}</small></div><Button variant="secondary" disabled={matchConfirmed} onClick={() => { setMatchConfirmed(true); toast.success('Match confirmed in local demo state') }}>{matchConfirmed ? 'Match confirmed' : 'Confirm match'}</Button></div> : <EmptyState title="No suggested invoice matches" detail="There are no settled payments to compare." />}{exceptions.map((item) => <div className="match-card" key={item.id}><div className="match-check muted"><CircleAlert size={16} /></div><div><strong>{item.id} · {item.provider}</strong><p>Settlement {formatINR(item.amount)} does not match a recorded payment</p><small>Needs human review · No automatic adjustments</small></div></div>)}</Panel><Panel title="Matching controls"><p className="panel-copy">Suggested matches are based on mock invoice IDs and payment amounts. Confirmation changes only the local demo interface.</p><Button variant="secondary" onClick={() => toast.info('Automatic matching is not enabled for this prototype')}>Review matching rules</Button></Panel></div>
  </div>
}

export function SecurityPage() {
  const [file, setFile] = useState<File | null>(null)
  const [imageUrl, setImageUrl] = useState('')
  const receipts = useDemoStore((state) => state.data.receipts)
  const addReceiptForReview = useDemoStore((state) => state.addReceiptForReview)
  const chooseFile = (selected?: File) => {
    if (!selected) return
    if (imageUrl) URL.revokeObjectURL(imageUrl)
    setFile(selected)
    setImageUrl(URL.createObjectURL(selected))
  }
  useEffect(() => () => {
    if (imageUrl) URL.revokeObjectURL(imageUrl)
  }, [imageUrl])
  return <div className="page-stack">
    <PageHeader eyebrow="PAYMENT SECURITY" title="Review receipts with care." subtitle="A safe place to preview evidence and flag items for human review." />
    <div className="security-warning"><ShieldCheck size={18} /><div><strong>Receipt verification is not available in this frontend prototype.</strong><p>Uploaded files are previewed locally only. No authenticity checks, OCR or fraud detection are performed.</p></div></div>
    <div className="dashboard-lower-grid security-grid"><Panel title="Receipt image upload"><label className="upload-zone"><input type="file" accept="image/*" onChange={(event) => chooseFile(event.target.files?.[0])} /><span className="upload-icon"><Upload size={19} /></span><strong>Choose a receipt image</strong><span>JPG, PNG or WebP · preview stays in this browser</span><span className="button button-secondary"><FileImage size={15} /> Browse files</span></label>{imageUrl && <div className="receipt-preview"><img src={imageUrl} alt="Selected receipt preview" /><div><strong>{file?.name}</strong><small>{file ? `${Math.round(file.size / 1024)} KB · Local preview` : 'Local preview'}</small><button className="table-action" onClick={() => { if (!file) return; addReceiptForReview(file.name); toast.success('Added to shared demo review history; not verified') }}>Add to review history</button></div></div>}</Panel>
      <Panel title="Extracted information"><div className="not-verified"><ShieldCheck size={20} /><strong>Not verified</strong><span>Automated extraction is unavailable</span></div><div className="extraction-fields"><div><span>Merchant</span><b>—</b></div><div><span>Amount</span><b>—</b></div><div><span>Date</span><b>—</b></div><div><span>Reference</span><b>—</b></div><div><span>Verification state</span><b>Human review required</b></div></div><Button variant="secondary" onClick={() => toast.info('Verification controls are not connected in this demo')}>Mark for manual review</Button></Panel></div>
    <Panel title="Receipt review history"><div className="table-scroll"><table><thead><tr><th>File</th><th>Added</th><th>Review status</th><th>Verification</th></tr></thead><tbody>{receipts.map((item) => <tr key={item.id}><td><strong>{item.filename}</strong></td><td>{item.addedAt}</td><td><Status>{item.status}</Status></td><td><span className="muted-text">{item.verification} · demo only</span></td></tr>)}</tbody></table></div></Panel>
  </div>
}

export function GrowthPage() {
  const data = useDemoStore((state) => state.data)
  const [months, setMonths] = useState<3 | 6>(6)
  const topProduct = data.products.reduce((top, product) => product.units > top.units ? product : top, data.products[0])
  return <div className="page-stack">
    <PageHeader eyebrow="BUSINESS GROWTH ADVISOR" title="Find the signal in your sales." subtitle="Explore product performance and margins using synthetic business records." />
    <div className="synthetic-note"><span className="online-dot" /> Synthetic product records · Trends are illustrative, not recommendations</div>
    <div className="metric-grid metric-grid-3"><Metric label="Product sales (demo period)" value={data.products.reduce((sum, product) => sum + product.revenue, 0)} note="Across tracked products" /><Metric label="Average gross margin" value={`${(data.products.reduce((sum, product) => sum + product.margin, 0) / data.products.length).toFixed(1)}%`} note="Across tracked products" /><Metric label="Top-selling product" value={topProduct.name} note={`${topProduct.units} units · demo`} /></div>
    <div className="dashboard-main-grid"><Panel title="Collected sales and operating margin" action={<select className="select-compact" aria-label="Sales period" value={months} onChange={(event) => setMonths(Number(event.target.value) as 3 | 6)}><option value={6}>Last 6 months</option><option value={3}>Last 3 months</option></select>}><RevenueBars payments={data.payments} expenses={data.expenses} months={months} /></Panel><Panel title="Payment mix"><PaymentMethodBars payments={data.payments} /><div className="mix-footnote">Settled demo payments · percentage by method</div></Panel></div>
    <Panel title="Product performance" action={<span className="muted-text">Demo records · INR</span>}><div className="table-scroll"><table><thead><tr><th>Product</th><th>Units sold</th><th className="align-right">Sales revenue</th><th>Gross margin</th><th>Trend</th></tr></thead><tbody>{data.products.map((item) => <tr key={item.id}><td><strong>{item.name}</strong></td><td>{item.units}</td><td className="align-right amount">{formatINR(item.revenue)}</td><td>{item.margin}%</td><td><span className="positive">↑ Stable</span></td></tr>)}</tbody></table></div></Panel>
    <div className="recommendation"><div className="recommendation-icon"><Sparkles size={17} /></div><div><div className="eyebrow">EVIDENCE-BASED OBSERVATION · DEMO PREVIEW</div><strong>{topProduct.name} leads tracked unit sales.</strong><p>In the synthetic dataset, this product has {topProduct.units} units sold and a {topProduct.margin}% gross margin. Consider checking stock availability before making any change. This is a descriptive observation, not an automated action.</p></div></div>
  </div>
}

export function VoicePage() {
  const [language, setLanguage] = useState<Language>('English')
  const [recording, setRecording] = useState(false)
  const summary = getFinancialSummary(useDemoStore((state) => state.data))
  return <div className="page-stack">
    <PageHeader eyebrow="MULTILINGUAL VOICE ASSISTANT" title="Talk through the numbers." subtitle="A preview of a voice-first experience for busy moments in your day." />
    <div className="security-warning"><Headphones size={18} /><div><strong>Speech services are unavailable in this prototype.</strong><p>Microphone capture and speech playback are not connected. Controls below are interface previews only.</p></div></div>
    <div className="voice-layout"><Panel title="Voice controls"><label className="field-label">Conversation language<select value={language} onChange={(event) => setLanguage(event.target.value as Language)}><option>English</option><option>Hindi</option><option>Kannada</option></select></label><div className="voice-control-main"><button className={`voice-mic ${recording ? 'recording' : ''}`} onClick={() => setRecording(!recording)} aria-label={recording ? 'Stop demo recording' : 'Start demo recording'}>{recording ? <Pause size={23} /> : <Mic size={23} />}</button><strong>{recording ? 'Demo recording state' : 'Ready when you are'}</strong><span>{recording ? 'No audio is being captured.' : 'Tap to preview microphone control'}</span></div><Button variant="secondary" className="full-width" onClick={() => toast.info('Speech recognition is unavailable')}>{recording ? 'Stop preview' : 'Start voice preview'} <AudioLines size={15} /></Button></Panel>
      <Panel title="Conversation preview"><div className="voice-transcript"><div><span className="transcript-label">YOU · {language.toUpperCase()}</span><p>What payments are expected this week?</p></div><div><span className="transcript-label">ARTHOS · DEMO PREVIEW</span><p>There are {formatINR(summary.expectedReceipts)} in expected receipts in this demo scenario. This amount is counted once in the cash flow forecast.</p></div><button className="button button-secondary" onClick={() => toast.info('Speech playback is unavailable')}><Play size={14} /> Play response preview</button></div></Panel></div>
    <Panel title="Recent voice conversations"><EmptyState title="No live conversations" detail="Voice history will appear here when speech services are available. Nothing is being recorded." /></Panel>
  </div>
}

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

export function ReportsPage() {
  const data = useDemoStore((state) => state.data)
  const [period, setPeriod] = useState<ReportPeriod>('December 2026')
  const exportCsv = () => {
    const rows = [['Transaction ID', 'Customer', 'Invoice', 'Date', 'Method', 'Status', 'Amount INR'], ...data.payments.map((item) => [item.id, getCustomerName(data, item.customerId), item.invoiceId, item.date, item.method, item.status, item.amount.toString()])]
    const csv = rows.map((row) => row.map((field) => `"${field.replaceAll('"', '""')}"`).join(',')).join('\r\n')
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = 'arthos-demo-transactions.csv'
    anchor.click()
    URL.revokeObjectURL(url)
    toast.success('CSV exported from synthetic demo records')
  }
  const summary = getFinancialSummary(data)
  const periodSummary = getPeriodSummary(data, period)
  return <div className="page-stack">
    <PageHeader eyebrow="REPORTS" title="Useful numbers, clearly presented." subtitle="Explore financial, recovery and reconciliation snapshots from the demo ledger." actions={<Button variant="secondary" onClick={exportCsv}><ArrowDownToLine size={15} /> Export transactions CSV</Button>} />
    <div className="synthetic-note"><span className="online-dot" /> Reports contain synthetic demo records only</div>
    <Panel title="Financial summary" action={<select value={period} className="select-compact" onChange={(event) => setPeriod(event.target.value as ReportPeriod)}><option>December 2026</option><option>November 2026</option><option>Last 90 days</option><option>Demo period</option></select>}>
      <div className="report-stat-grid"><ReportStat label="Collected revenue" value={formatINR(periodSummary.revenue)} /><ReportStat label="Paid expenses" value={formatINR(periodSummary.expenses)} /><ReportStat label="Open receivables" value={formatINR(summary.outstanding)} /><ReportStat label="Upcoming obligations" value={formatINR(summary.upcomingObligations)} /></div><div className="report-chart"><RevenueBars payments={data.payments} expenses={data.expenses} /></div>
    </Panel>
    <div className="dashboard-lower-grid"><Panel title="Recovery report"><div className="report-list"><div><span>Open invoices</span><b>{data.invoices.filter((item) => item.status !== 'Paid').length}</b></div><div><span>Overdue balance</span><b>{formatINR(summary.overdue)}</b></div><div><span>Potential recovery estimate</span><b>{formatINR(summary.potentialRecovery)}</b></div></div><Link to="/recovery" className="text-link">Open recovery <ArrowRight size={13} /></Link></Panel><Panel title="Reconciliation report"><div className="report-list"><div><span>Settled</span><b>{data.settlements.filter((item) => item.status === 'Settled').length}</b></div><div><span>In transit</span><b>{data.settlements.filter((item) => item.status === 'In transit').length}</b></div><div><span>Exceptions</span><b>{data.settlements.filter((item) => item.status === 'Exception').length}</b></div></div><Link to="/reconciliation" className="text-link">Open reconciliation <ArrowRight size={13} /></Link></Panel></div>
    <div className="report-period-note">Financial summary reflects {period}. Trend chart shows the full synthetic demo period. This dataset is not audited or tax-ready.</div>
  </div>
}

function ReportStat({ label, value }: { label: string; value: string }) {
  return <div className="report-stat"><span>{label}</span><strong>{value}</strong></div>
}

export function ApprovalsPage() {
  const approvals = useDemoStore((state) => state.data.approvals)
  const updateApproval = useDemoStore((state) => state.updateApproval)
  const pending = approvals.filter((item) => item.status === 'Pending')
  const history = approvals.filter((item) => item.status !== 'Pending')
  const decide = (id: string, status: 'Approved' | 'Rejected') => {
    updateApproval(id, status)
    toast.success(`Action ${status.toLowerCase()} locally; no external action was taken`)
  }
  return <div className="page-stack">
    <PageHeader eyebrow="APPROVAL CENTER" title="You’re in control." subtitle="Review suggested actions before anything moves forward." />
    <div className="synthetic-note"><span className="online-dot" /> Approvals only change local demo state. Nothing is sent or executed.</div>
    <div className="approval-summary"><div><span>Awaiting your review</span><strong>{pending.length}</strong></div><div><span>Approved in this demo</span><strong>{history.filter((item) => item.status === 'Approved').length}</strong></div><div><span>Rejected in this demo</span><strong>{history.filter((item) => item.status === 'Rejected').length}</strong></div></div>
    <Panel title="Pending actions">{pending.length ? <div className="approval-list">{pending.map((item) => <article className="approval-card" key={item.id}><div className="approval-symbol"><Clock3 size={17} /></div><div className="approval-main"><div className="approval-title"><strong>{item.title}</strong><Status>Pending</Status></div><p>{item.description}</p><small>{item.createdAt}{item.amount ? ` · ${formatINR(item.amount)}` : ''}</small><div className="approval-disclaimer">Local preview only. This will not contact a customer, move funds, or change provider records.</div></div><div className="approval-actions"><Button variant="secondary" onClick={() => decide(item.id, 'Rejected')}>Reject</Button><Button onClick={() => decide(item.id, 'Approved')}>Approve locally</Button></div></article>)}</div> : <EmptyState title="You’re all caught up" detail="New suggested actions will appear here for your review." />}</Panel>
    <Panel title="Action history">{history.length ? <div className="activity-feed">{history.map((item) => <div className="activity-row" key={item.id}><span className={`activity-dot ${item.status === 'Approved' ? 'dot-approved' : 'dot-rejected'}`} /><div><strong>{item.title}</strong><p>{item.description}</p></div><small>{item.createdAt}</small><Status>{item.status}</Status></div>)}</div> : <EmptyState title="No completed decisions yet" detail="Approved and rejected demo actions will be listed here." />}</Panel>
  </div>
}

export function SettingsPage() {
  const merchant = useDemoStore((state) => state.data.merchant)
  const updateMerchant = useDemoStore((state) => state.updateMerchant)
  const [profile, setProfile] = useState({ name: merchant.name, owner: merchant.owner, email: merchant.email, phone: merchant.phone, address: merchant.address })
  const [language, setLanguage] = useState<Language>(merchant.language)
  const [saved, setSaved] = useState(false)
  const [notifications, setNotifications] = useState({ approval: true, reports: false, recovery: true })
  return <div className="page-stack">
    <PageHeader eyebrow="SETTINGS" title="Your workspace preferences." subtitle="Manage demo profile, language and notification preferences." />
    <div className="synthetic-note"><span className="online-dot" /> Demo settings are local preview controls. No provider credentials are stored.</div>
    <div className="settings-layout"><Panel title="Merchant profile"><div className="settings-form"><label className="field-label">Business name<input value={profile.name} onChange={(event) => setProfile((value) => ({ ...value, name: event.target.value }))} /></label><label className="field-label">Business owner<input value={profile.owner} onChange={(event) => setProfile((value) => ({ ...value, owner: event.target.value }))} /></label><label className="field-label">Email address<input type="email" value={profile.email} onChange={(event) => setProfile((value) => ({ ...value, email: event.target.value }))} /></label><label className="field-label">Phone number<input value={profile.phone} onChange={(event) => setProfile((value) => ({ ...value, phone: event.target.value }))} /></label><label className="field-label">Business address<textarea value={profile.address} onChange={(event) => setProfile((value) => ({ ...value, address: event.target.value }))} rows={2} /></label><Button onClick={() => { if (!profile.name.trim() || !profile.owner.trim()) { toast.error('Business and owner name are required'); return } updateMerchant({ name: profile.name.trim(), owner: profile.owner.trim(), email: profile.email, phone: profile.phone, address: profile.address }); setSaved(true); toast.success('Profile preview saved locally') }}>{saved ? <Check size={15} /> : null} Save profile preview</Button></div></Panel>
      <div className="page-stack"><Panel title="Preferences"><label className="field-label">Assistant language<select value={language} onChange={(event) => setLanguage(event.target.value as Language)}><option>English</option><option>Hindi</option><option>Kannada</option></select></label><div className="toggle-list">{Object.entries({ approval: 'Approval reminders', reports: 'Weekly report preview', recovery: 'Recovery priority updates' }).map(([key, label]) => <label key={key}><span><strong>{label}</strong><small>Local interface preference</small></span><input type="checkbox" checked={notifications[key as keyof typeof notifications]} onChange={(event) => setNotifications((value) => ({ ...value, [key]: event.target.checked }))} /></label>)}</div><Button variant="secondary" onClick={() => { updateMerchant({ language }); localStorage.setItem('arthos-demo-language', language); toast.success('Preferences saved for this preview') }}>Save preferences</Button></Panel><Panel title="Provider connections"><div className="provider-list">{[['Payments', 'Not connected'], ['Bank account', 'Not connected'], ['Messaging', 'Not connected'], ['AI services', 'Not connected'], ['Speech services', 'Not connected']].map(([label, status]) => <div key={label}><span><strong>{label}</strong><small>External integration</small></span><Status>{status}</Status></div>)}</div><div className="dialog-preview"><CircleAlert size={15} /> No integrations are active. Never enter real credentials in this prototype.</div></Panel></div></div>
  </div>
}

function PageHeader({ eyebrow, title, subtitle, actions }: { eyebrow: string; title: string; subtitle: string; actions?: React.ReactNode }) {
  return <div className="page-heading"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{subtitle}</p></div>{actions && <div className="heading-actions">{actions}</div>}</div>
}
