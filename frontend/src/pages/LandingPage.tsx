import { Link } from 'react-router-dom'
import { ArrowRight, CheckCircle2, Sparkles } from 'lucide-react'
import { CashFlowChart } from '../components/Charts'
import { initialDemoData } from '../data/mockData'
import { formatINR, getFinancialSummary } from '../lib/finance'
import { ThemeToggle } from '../components/ThemeToggle'

const titleEyebrow = (text: string) => <div className="eyebrow">{text}</div>

export function LandingPage() {
  const demoSummary = getFinancialSummary(initialDemoData)
  return <div className="landing">
    <header className="landing-nav"><Link to="/" className="brand brand-link"><span className="brand-mark"><Sparkles size={18} /></span><strong>ArthOS</strong></Link><span className="demo-pill"><span className="online-dot" />Interactive prototype</span><div className="landing-nav-actions"><ThemeToggle /><Link to="/login" className="button button-primary">Open demo <ArrowRight size={15} /></Link></div></header>
    <section className="landing-hero">
      {titleEyebrow('THE AUTONOMOUS FINANCIAL EMPLOYEE')}
      <h1>More clarity for your<br /><span>business finances.</span></h1>
      <p>One calm, connected workspace to understand your cash flow, stay on top of payments, and make better decisions for your business.</p>
      <div className="landing-actions"><Link to="/login" className="button button-primary">Explore the demo <ArrowRight size={16} /></Link><a href="#agents" className="button button-secondary">Meet your AI team</a></div>
      <div className="landing-note"><CheckCircle2 size={15} /> Built for Indian small businesses <span>·</span> Demo data only, no live payments</div>
    </section>
    <section className="landing-preview">
      <div className="preview-topbar"><span className="brand-mark"><Sparkles size={15} /></span><strong>Sharma Electronics</strong><span>Overview</span><span className="preview-status">● Static sample · sign in for ledger</span></div>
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
