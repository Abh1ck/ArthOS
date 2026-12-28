import { Languages } from '../Languages'
import { specialists } from '../specialists'
import { useEffect } from 'react'
import { motion, AnimatePresence, useReducedMotion } from 'motion/react'
import { Brand, Mark } from './Marks'
import { Avatar, Drawer } from './Owner'
import { Floating } from './Munshi'
import { useOwner, details, saveProfile, problem } from '../services/owner'
import { toast } from 'sonner'
import { prefer, t } from '../i18n'
import { useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  PanelLeft,
  ArrowLeftRight,
  AudioLines,
  Bell,
  BriefcaseBusiness,
  ChartNoAxesCombined,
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
  { label: 'Munshi', path: '/assistant', icon: MessageSquareText },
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
  const reduce = useReducedMotion()
  const [menuOpen, setMenuOpen] = useState(false)
  const me = useApi<Me>('/me')
  const approvals = useApi<Page<unknown>>('/approvals?status=pending')
  const location = useLocation()
  const navigate = useNavigate()
  const current = navigation.find((item) => item.path === location.pathname)

  const profile = useOwner()
  const [drawer, show] = useState(location.state?.onboarding === true)
  const [small, collapse] = useState(() => localStorage.getItem('rail') === 'small')
  useEffect(() => {
    if (profile.data) prefer(profile.data.language)
  }, [profile.data])
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setMenuOpen(false)
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  }, [])
  if (me.error || approvals.error || (me.data?.user && profile.error))
    return (
      <div role="alert">
        {t('Please check the details and retry')}{' '}
        <button
          onClick={() => {
            void me.refetch()
            void profile.refetch()
            void approvals.refetch()
          }}
        >
          {t('Retry')}
        </button>
        <button onClick={logout}>{t('Sign out')}</button>
      </div>
    )
  if (!me.data || !approvals.data || (me.data.user && !profile.data))
    return <div className="skeleton">{t('Loading…')}</div>
  const owner = profile.data,
    count = approvals.data.total
  const title = current?.label || 'Settings'
  const agent = specialists.findIndex((a) => location.pathname === '/' + a[0])
  return (
    <div className={'app-shell ' + (small ? 'compact' : '')}>
      {menuOpen && (
        <button aria-label={t('Close')} className="mobile-backdrop" onClick={() => setMenuOpen(false)} />
      )}
      <aside className={'sidebar ' + (menuOpen ? 'sidebar-open' : '')}>
        <div className="row between">
          <Brand />
          <button
            className="icon-button collapse"
            aria-label={t('Menu')}
            aria-expanded={!small}
            onClick={() => {
              localStorage.setItem('rail', small ? 'large' : 'small')
              collapse(!small)
            }}
          >
            <PanelLeft size={18} />
          </button>
          <button
            className="icon-button mobile-close"
            aria-label={t('Close')}
            onClick={() => setMenuOpen(false)}
          >
            <X />
          </button>
        </div>
        <button
          className="merchant-switch"
          onClick={() => {
            setMenuOpen(false)
            show(true)
          }}
        >
          <span className="merchant-avatar">{me.data.merchant.name.slice(0, 2)}</span>
          <span className="merchant-details">
            <strong>{me.data.merchant.name}</strong>
            <small>{t(owner?.demo ? 'Synthetic demo' : 'Business')}</small>
          </span>
        </button>
        <nav className="main-nav">
          {[...navigation, { label: 'Settings', path: '/settings', icon: Settings }].map(
            ({ label, path, icon: Icon }) => (
              <NavLink
                key={path}
                to={path}
                aria-label={t(label)}
                title={t(label)}
                className={({ isActive }) => 'nav-link ' + (isActive ? 'active' : '')}
                onClick={() => setMenuOpen(false)}
              >
                <NavMark path={path} fallback={<Icon size={18} />} />
                <span>{t(label)}</span>
                {path === '/approvals' && count > 0 && <span className="nav-count">{count}</span>}
              </NavLink>
            ),
          )}
        </nav>
      </aside>
      <main className="main-area" inert={menuOpen}>
        <header className="topbar">
          <button
            className="mobile-menu icon-button"
            aria-label={t('Menu')}
            onClick={() => setMenuOpen(true)}
          >
            <Menu />
          </button>
          <div className="breadcrumb">
            {agent >= 0 ? <Mark index={agent} size={30} /> : t('Workspace')} / <strong>{t(title)}</strong>
          </div>
          <div className="topbar-actions">
            {owner?.demo && <span className="demo-pill">{t('Synthetic demo')}</span>}
            {owner && (
              <Languages
                onChange={(language) =>
                  void saveProfile({ ...details(owner), language }).catch((e) => toast.error(problem(e)))
                }
              />
            )}
            <ThemeToggle />
            {owner?.notify !== false && (
              <button
                className="icon-button notification-button"
                aria-label={t('Approvals') + ' ' + count}
                onClick={() => navigate('/approvals')}
              >
                <Bell size={19} />
                {count > 0 && <i className="notification-dot" />}
              </button>
            )}
            {owner && (
              <button aria-label={t('Profile')} className="user-button" onClick={() => show(true)}>
                <Avatar owner={owner} />
              </button>
            )}
          </div>
        </header>
        <motion.div
          className="page-container"
          key={location.pathname}
          initial={reduce ? false : { opacity: 0, y: 5 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduce ? 0 : 0.23, ease: [0.22, 1, 0.36, 1] }}
        >
          <Outlet context={() => show(true)} />
        </motion.div>
        <footer className="app-footer">
          {owner?.demo && t('Synthetic demo')} ·{' '}
          <button className="text-link" onClick={logout}>
            {t('Sign out')}
          </button>
        </footer>
      </main>
      {owner && <Floating key={owner.email} owner={owner} profile={() => show(true)} />}
      <AnimatePresence>
        {drawer && owner && <Drawer owner={owner} close={() => show(false)} />}
      </AnimatePresence>
    </div>
  )
}

function NavMark({ path, fallback }: { path: string; fallback: React.ReactNode }) {
  const i = specialists.findIndex(([slug]) => path === '/' + slug)
  return i >= 0 || path === '/assistant' ? <Mark index={i} size={23} /> : fallback
}
