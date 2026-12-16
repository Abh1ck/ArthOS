import {t} from '../i18n'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { ArrowRight, CircleAlert, Sparkles } from 'lucide-react'
import { Button } from '../components/ui'
import { ThemeToggle } from '../components/ThemeToggle'
import { useDemoStore } from '../store/useDemoStore'
import type { Language } from '../types'

export function OnboardingPage() {
  const navigate = useNavigate()
  const merchant = useDemoStore((state) => state.data.merchant)
  const updateMerchant = useDemoStore((state) => state.updateMerchant)
  const savedLanguage = localStorage.getItem('arthos-demo-language')
  const [language, setLanguage] = useState<Language>(savedLanguage === 'Hindi' || savedLanguage === 'Kannada' ? savedLanguage : 'English')
  const [business, setBusiness] = useState(merchant.name)
  const [owner, setOwner] = useState(merchant.owner)
  return <div className="auth-page"><div className="auth-brand"><Link to="/" className="brand brand-link"><span className="brand-mark"><Sparkles size={18} /></span><strong>ArthOS</strong></Link><ThemeToggle /></div><section className="auth-card">
    <div className="eyebrow">SET UP YOUR DEMO</div><h1>A workspace that<br />feels like yours.</h1><p>Review the fictional merchant profile used across this prototype.</p>
    <label className="field-label">{t("Business name")}<input value={business} onChange={(event) => setBusiness(event.target.value)} /></label><label className="field-label">Owner name<input value={owner} onChange={(event) => setOwner(event.target.value)} /></label><label className="field-label">{t("Assistant language")}<select value={language} onChange={(event) => setLanguage(event.target.value as Language)}><option value="English">{t("English")}</option><option value="Hindi">{t("Hindi")}</option><option value="Kannada">{t("Kannada")}</option></select></label>
    <Button className="auth-submit" onClick={() => { if (!business.trim() || !owner.trim()) { toast.error('Business and owner name are required'); return } updateMerchant({ name: business.trim(), owner: owner.trim(), language }); toast.success('Demo workspace ready'); navigate('/dashboard') }}>Launch dashboard <ArrowRight size={16} /></Button>
    <div className="auth-demo-note"><CircleAlert size={15} /> Your edits are local to this screen; centralized mock records are synthetic.</div>
  </section></div>
}
