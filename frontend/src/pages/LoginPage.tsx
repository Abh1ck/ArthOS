import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, CircleAlert, Sparkles } from 'lucide-react'
import { Button } from '../components/ui'
import { ThemeToggle } from '../components/ThemeToggle'
import type { Language } from '../types'

export function LoginPage() {
  const navigate = useNavigate()
  const [language, setLanguage] = useState<Language>('English')
  const [name, setName] = useState('Rajesh Sharma')
  return <div className="auth-page"><div className="auth-brand"><Link to="/" className="brand brand-link"><span className="brand-mark"><Sparkles size={18} /></span><strong>ArthOS</strong></Link><ThemeToggle /></div><section className="auth-card">
    <div className="eyebrow">DEMO WORKSPACE</div><h1>Welcome to your<br />financial workspace.</h1><p>Sign in is simulated for this frontend preview. No account or credentials are required.</p>
    <label className="field-label">Merchant owner<input value={name} onChange={(event) => setName(event.target.value)} /></label>
    <label className="field-label">Preferred language<select value={language} onChange={(event) => setLanguage(event.target.value as Language)}><option>English</option><option>Hindi</option><option>Kannada</option></select></label>
    <Button className="auth-submit" onClick={() => { localStorage.setItem('arthos-demo-language', language); navigate('/onboarding') }}>Continue with demo <ArrowRight size={16} /></Button>
    <div className="auth-demo-note"><CircleAlert size={15} /> This is a clearly labelled demo login. No personal data is saved.</div>
    <Link className="auth-back" to="/">Back to product overview</Link>
    <span className="sr-only">Welcome, {name}</span>
  </section></div>
}
