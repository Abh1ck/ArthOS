import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Sparkles } from 'lucide-react'
import { ThemeToggle } from '../components/ThemeToggle'
import { Button } from '../components/ui'
import { login } from '../services/api'

const merchants = [
  ['Sharma Electronics', '2f42d85d-4ea0-595f-93af-5942b83ebdd2', 'owner+sh@arthos-demo.invalid'],
  ['Gupta Fashion Store', '5fca04a4-057b-5d35-a86d-5e6e0072bbae', 'owner+gf@arthos-demo.invalid'],
  ['Namma Cafe', 'dd67deb5-500c-5939-a2fd-c27cc7f46eee', 'owner+nc@arthos-demo.invalid'],
]
export function LoginPage() {
  const [index, select] = useState(0)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()
  const [, id, email] = merchants[index]
  return (
    <div className="auth-page">
      <div className="auth-brand">
        <Link to="/" className="brand brand-link">
          <Sparkles size={18} />
          ArthOS
        </Link>
        <ThemeToggle />
      </div>
      <form
        className="auth-card"
        onSubmit={async (e) => {
          e.preventDefault()
          setBusy(true)
          setError('')
          try {
            await login(id, email, String(new FormData(e.currentTarget).get('key')))
            navigate('/dashboard', { replace: true })
          } catch (err) {
            setError((err as Error).message)
            setBusy(false)
          }
        }}
      >
        <div className="eyebrow">SYNTHETIC DEMO</div>
        <h1>Welcome to your financial workspace.</h1>
        <label className="field-label">
          Merchant
          <select value={index} onChange={(e) => select(+e.target.value)}>
            {merchants.map(([name], i) => (
              <option key={name} value={i}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <p>{email}</p>
        <label className="field-label">
          Demo login key
          <input required minLength={32} type="password" name="key" autoComplete="off" />
        </label>
        {error && <p role="alert">{error}</p>}
        <Button className="auth-submit" disabled={busy}>
          {busy ? 'Connecting…' : 'Sign in'}
        </Button>
        <p className="auth-demo-note">Use the local backend demo secret. Never enter banking credentials.</p>
      </form>
    </div>
  )
}
