import { useState } from 'react'
import { Sparkles } from 'lucide-react'
import { PaymentMethodBars, RevenueBars } from '../components/Charts'
import { Metric, Panel } from '../components/ui'
import { useDemoStore } from '../store/useDemoStore'
import { formatINR } from '../lib/finance'
import { PageHeader } from './shared'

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
