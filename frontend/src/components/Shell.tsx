import { useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  Activity, ArrowLeftRight, AudioLines, Bell, BriefcaseBusiness, ChartNoAxesCombined,
  ChevronDown, CircleDollarSign, ClipboardCheck, FileBarChart, FileCheck2,
  LayoutDashboard, Menu, MessageSquareText, Settings, ShieldCheck, X,
} from 'lucide-react'
import { ThemeToggle } from './ThemeToggle'
import { useDemoStore } from '../store/useDemoStore'

const navigation = [
  { label: 'Overview', path: '/dashboard', icon: LayoutDashboard },
  { label: 'AI Assistant', path: '/assistant', icon: MessageSquareText },
  { label: 'Finance Manager', path: '/finance', icon: BriefcaseBusiness },
  { label: 'Payment Recovery', path: '/recovery', icon: CircleDollarSign },
  { label: 'Reconciliation', path: '/reconciliation', icon: FileCheck2 },
  { label: 'Payment Security', path: '/security', icon: ShieldCheck },
  { label: 'Growth Insights', path: '/growth', icon: ChartNoAxesCombined },
  { label: 'Voice Assistant', path: '/voice', icon: AudioLines },
  { label: 'Transactions', path: '/transactions', icon: ArrowLeftRight },
  { label: 'Reports', path: '/reports', icon: FileBarChart },
  { label: 'Approvals', path: '/approvals', icon: ClipboardCheck },
]

export function AppShell() {
  const [menuOpen, setMenuOpen] = useState(false)
  const merchant = useDemoStore((state) => state.data.merchant)
  const pendingCount = useDemoStore((state) => state.data.approvals.filter((item) => item.status === 'Pending').length)
  const location = useLocation()
  const navigate = useNavigate()
  const current = navigation.find((item) => item.path === location.pathname)

  return (
    <div className="app-shell">
      {menuOpen && <button className="mobile-backdrop" aria-label="Close navigation" onClick={() => setMenuOpen(false)} />}
      <aside className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}>
        <div className="brand"><div className="brand-mark"><Activity size={19} /></div><div><strong>ArthOS</strong><small>FINANCIAL OPERATIONS</small></div><button className="icon-button mobile-close" onClick={() => setMenuOpen(false)} aria-label="Close menu"><X size={18} /></button></div>
        <button className="merchant-switch" onClick={() => navigate('/settings')}>
          <span className="merchant-avatar">SE</span><span className="merchant-details"><strong>{merchant.name}</strong><small>Demo workspace</small></span><ChevronDown size={15} />
        </button>
        <div className="sidebar-label">WORKSPACE</div>
        <nav className="main-nav" aria-label="Main navigation">
          {navigation.map(({ label, path, icon: Icon }) => (
            <NavLink key={path} to={path} onClick={() => setMenuOpen(false)} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <Icon size={17} strokeWidth={1.8} /><span>{label}</span>
              {label === 'Approvals' && pendingCount > 0 && <span className="nav-count">{pendingCount}</span>}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="workspace-note"><span className="online-dot" /><span><strong>Demo mode</strong><small>No live services connected</small></span></div>
          <NavLink to="/settings" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`} onClick={() => setMenuOpen(false)}><Settings size={17} /><span>Settings</span></NavLink>
          <div className="sidebar-footer"><span>ArthOS preview</span><span>v0.1.0</span></div>
        </div>
      </aside>
      <main className="main-area">
        <header className="topbar">
          <button className="icon-button mobile-menu" onClick={() => setMenuOpen(true)} aria-label="Open menu"><Menu size={19} /></button>
          <div className="breadcrumb"><span>Workspace</span><span>/</span><strong>{current?.label ?? 'Settings'}</strong></div>
          <div className="topbar-actions"><span className="demo-pill"><span className="online-dot" />Synthetic demo data</span><ThemeToggle /><button className="icon-button notification-button" aria-label={`${pendingCount} pending approvals`} onClick={() => navigate('/approvals')}><Bell size={18} />{pendingCount > 0 && <span className="notification-dot" />}</button><button className="user-button" onClick={() => navigate('/settings')}><span className="user-avatar">RS</span><ChevronDown size={14} /></button></div>
        </header>
        <div className="page-container"><Outlet /></div>
        <footer className="app-footer">ArthOS is a frontend-only prototype. No payments, messages, AI calls, or receipt verification are live.</footer>
      </main>
    </div>
  )
}
