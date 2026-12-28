import { useLocale } from './i18n'
import { MotionConfig } from 'motion/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { useEffect } from 'react'
import { cache, useSession, logout } from './services/api'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Toaster } from 'sonner'
import './App.css'
import './premium.css'
import './identity.css'
import { AppShell } from './components/Shell'
import { ThemeProvider } from './ThemeProvider'
import { useTheme } from './theme'
import {
  ApprovalsPage,
  AssistantPage,
  DashboardPage,
  FinancePage,
  GrowthPage,
  LandingPage,
  LoginPage,
  ReconciliationPage,
  RecoveryPage,
  ReportsPage,
  SecurityPage,
  SettingsPage,
  TransactionsPage,
  VoicePage,
} from './pages'

function AppRoutes() {
  const { language } = useLocale()
  useEffect(() => {
    document.documentElement.lang = language === 'Hindi' ? 'hi' : language === 'Kannada' ? 'kn' : 'en'
  }, [language])
  const { token, expires } = useSession()
  useEffect(() => {
    if (!token) return
    const timer = setTimeout(logout, Math.max(0, expires - Date.now()))
    return () => clearTimeout(timer)
  }, [token, expires])
  const { theme } = useTheme()

  return (
    <BrowserRouter>
      <Toaster position="top-center" richColors theme={theme} />
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/onboarding" element={<Navigate to="/register" replace />} />
        <Route path="/register" element={<LoginPage key="register" />} />
        <Route path="/oauth/callback" element={<LoginPage key="callback" />} />
        <Route element={token ? <AppShell /> : <Navigate to="/login" replace />}>
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/assistant" element={<AssistantPage />} />
          <Route path="/finance" element={<FinancePage />} />
          <Route path="/recovery" element={<RecoveryPage />} />
          <Route path="/reconciliation" element={<ReconciliationPage />} />
          <Route path="/security" element={<SecurityPage />} />
          <Route path="/growth" element={<GrowthPage />} />
          <Route path="/voice" element={<VoicePage />} />
          <Route path="/transactions" element={<TransactionsPage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/approvals" element={<ApprovalsPage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={cache}>
      <ThemeProvider>
        <MotionConfig reducedMotion="user">
          <AppRoutes />
        </MotionConfig>
      </ThemeProvider>
    </QueryClientProvider>
  )
}
