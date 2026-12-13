import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Toaster } from 'sonner'
import './App.css'
import { AppShell } from './components/Shell'
import { ThemeProvider } from './ThemeProvider'
import { useTheme } from './theme'
import {
  ApprovalsPage, AssistantPage, DashboardPage, FinancePage, GrowthPage, LandingPage,
  LoginPage, OnboardingPage, ReconciliationPage, RecoveryPage, ReportsPage, SecurityPage,
  SettingsPage, TransactionsPage, VoicePage,
} from './pages'

function AppRoutes() {
  const { theme } = useTheme()

  return <BrowserRouter>
    <Toaster position="bottom-right" richColors theme={theme} />
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/onboarding" element={<OnboardingPage />} />
      <Route element={<AppShell />}>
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
}

export default function App() {
  return <ThemeProvider><AppRoutes /></ThemeProvider>
}
