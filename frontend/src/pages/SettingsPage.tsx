import { useState } from 'react'
import { toast } from 'sonner'
import { Check, CircleAlert } from 'lucide-react'
import { Button, Panel, Status } from '../components/ui'
import { useDemoStore } from '../store/useDemoStore'
import type { Language } from '../types'
import { PageHeader } from './shared'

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
