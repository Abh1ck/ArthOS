import { useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  Activity,
  ArrowLeftRight,
  AudioLines,
  Bell,
  BriefcaseBusiness,
  ChartNoAxesCombined,
  ChevronDown,
  CircleDollarSign,
  ClipboardCheck,
  FileBarChart,
  FileCheck2,
  LayoutDashboard,
  Menu,
  MessageSquareText,
  Settings,
  ShieldCheck,
  X,
} from 'lucide-react'
import { ThemeToggle } from './ThemeToggle'
import { useApi, type Me, type Page, logout } from '../services/api'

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
  const me = useApi<Me>('/me')
  const approvals = useApi<Page<unknown>>('/approvals?status=pending')
  const location = useLocation()
  const navigate = useNavigate()
  const current = navigation.find((item) => item.path === location.pathname)

  if (me.error || approvals.error)
    return (
      <div className="auth-page">
        <div role="alert">
          Backend unavailable · {(me.error || approvals.error)?.message}
          <button
            className="button"
            onClick={() => {
              void me.refetch()
              void approvals.refetch()
            }}
          >
            Retry
          </button>
          <button className="button" onClick={logout}>
            Sign out
          </button>
        </div>
      </div>
    )
  if (!me.data || !approvals.data) return <div className="auth-page">Connecting to demo ledger?</div>
  const { merchant } = me.data
  const pendingCount = approvals.data.total
  return (
    <div className="app-shell">
      {menuOpen && (
        <button
          className="mobile-backdrop"
          aria-label="Close navigation"
          onClick={() => setMenuOpen(false)}
        />
      )}
      <aside className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}>
        <div className="brand">
          <div className="brand-mark">
            <Activity size={19} />
          </div>
          <div>
            <strong>ArthOS</strong>
            <small>FINANCIAL OPERATIONS</small>
          </div>
          <button
            className="icon-button mobile-close"
            onClick={() => setMenuOpen(false)}
            aria-label="Close menu"
          >
            <X size={18} />
          </button>
        </div>
        <button className="merchant-switch" onClick={() => navigate('/settings')}>
          <span className="merchant-avatar">{merchant.name.slice(0, 2).toUpperCase()}</span>
          <span className="merchant-details">
            <strong>{merchant.name}</strong>
            <small>Demo workspace</small>
          </span>
          <ChevronDown size={15} />
        </button>
        <div className="sidebar-label">WORKSPACE</div>
        <nav className="main-nav" aria-label="Main navigation">
          {navigation.map(({ label, path, icon: Icon }) => (
            <NavLink
              key={path}
              to={path}
              onClick={() => setMenuOpen(false)}
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
            >
              <Icon size={17} strokeWidth={1.8} />
              <span>{label}</span>
              {label === 'Approvals' && pendingCount > 0 && <span className="nav-count">{pendingCount}</span>}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="workspace-note">
            <span className="online-dot" />
            <span>
              <strong>Demo mode</strong>
              <small>API connected · synthetic</small>
            </span>
          </div>
          <NavLink
            to="/settings"
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
            onClick={() => setMenuOpen(false)}
          >
            <Settings size={17} />
            <span>Settings</span>
          </NavLink>
          <div className="sidebar-footer">
            <span>ArthOS preview</span>
            <span>v0.1.0</span>
          </div>
        </div>
      </aside>
      <main className="main-area">
        <header className="topbar">
          <button
            className="icon-button mobile-menu"
            onClick={() => setMenuOpen(true)}
            aria-label="Open menu"
          >
            <Menu size={19} />
          </button>
          <div className="breadcrumb">
            <span>Workspace</span>
            <span>/</span>
            <strong>{current?.label ?? 'Settings'}</strong>
          </div>
          <div className="topbar-actions">
            <span className="demo-pill">
              <span className="online-dot" />
              Synthetic demo data
            </span>
            <ThemeToggle />
            <button
              className="icon-button notification-button"
              aria-label={`${pendingCount} pending approvals`}
              onClick={() => navigate('/approvals')}
            >
              <Bell size={18} />
              {pendingCount > 0 && <span className="notification-dot" />}
            </button>
            <button className="user-button" onClick={() => navigate('/settings')}>
              <span className="user-avatar">{merchant.owner_name?.slice(0, 2).toUpperCase()}</span>
              <ChevronDown size={14} />
            </button>
          </div>
        </header>
        <div className="page-container">
          <Outlet />
        </div>
        <footer className="app-footer">
          Synthetic records · 13 Dec 2026 · No transfers or external reminders.{' '}
          <button className="text-link" onClick={logout}>
            Sign out
          </button>
        </footer>
      </main>
    </div>
  )
}
