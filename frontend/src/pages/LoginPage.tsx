import { Languages } from '../Languages'
import { useState, useEffect, useRef } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Brand } from '../components/Marks'
import { ThemeToggle } from '../components/ThemeToggle'
import { Button } from '../components/ui'
import { Choices, Fields } from '../components/Owner'
import { authenticate, empty, problem } from '../services/owner'
import { t, useLocale, prefer } from '../i18n'
import { baseUrl, login } from '../services/api'
const merchants = [
  ['Sharma Electronics', '2f42d85d-4ea0-595f-93af-5942b83ebdd2', 'owner+sh@arthos-demo.invalid'],
  ['Gupta Fashion Store', '5fca04a4-057b-5d35-a86d-5e6e0072bbae', 'owner+gf@arthos-demo.invalid'],
  ['Namma Cafe', 'dd67deb5-500c-5939-a2fd-c27cc7f46eee', 'owner+nc@arthos-demo.invalid'],
]
export function LoginPage() {
  const navigate = useNavigate(),
    path = useLocation().pathname,
    register = path === '/register'
  const { language } = useLocale()
  const [form, set] = useState({ ...empty, language }),
    [step, go] = useState(0),
    [index, select] = useState(0)
  const [email, setEmail] = useState(''),
    [password, setPassword] = useState(''),
    [again, confirm] = useState('')
  const route = useLocation()
  const [error, fail] = useState(route.state?.invalid ? t('Invalid sign-in details') : ''),
    [busy, wait] = useState(false),
    [google, enable] = useState(false)
  const started = useRef(false)
  useEffect(() => {
    if (started.current) return
    started.current = true
    if (path === '/oauth/callback') {
      const query = new URLSearchParams(location.search)
      const state = sessionStorage.getItem('state'),
        proof = sessionStorage.getItem('proof')
      sessionStorage.removeItem('state')
      sessionStorage.removeItem('proof')
      window.history.replaceState({}, '', '/login')
      if (state && proof && query.get('state') === state && query.get('code')) {
        void authenticate('/auth/google/finish', { state, proof, code: query.get('code') })
          .then(() => navigate('/dashboard', { replace: true }))
          .catch((e) => fail(problem(e)))
      } else navigate('/login', { replace: true, state: { invalid: true } })
    } else
      void fetch(baseUrl + '/auth/google')
        .then((r) => r.json())
        .then((x) => enable(x.enabled))
        .catch(() => enable(false))
  }, [navigate, path])
  async function submit(action: () => Promise<void>) {
    wait(true)
    fail('')
    try {
      await action()
      navigate('/dashboard', { replace: true })
    } catch (e) {
      fail(problem(e))
    } finally {
      wait(false)
    }
  }
  const [, id, owner] = merchants[index]
  return (
    <main className="access">
      <header className="row between">
        <Link to="/">
          <Brand />
        </Link>
        <div className="row">
          <Languages
            onChange={(lang) => {
              prefer(lang)
              set({ ...form, language: lang })
            }}
          />
          <ThemeToggle />
        </div>
      </header>
      <section className="access-card stack">
        <div className="row between">
          <h1>{t(register ? 'Create account' : 'Sign in')}</h1>
          <Link className="text-link" to={register ? '/login' : '/register'}>
            {t(register ? 'Sign in' : 'Create account')}
          </Link>
        </div>
        {register && (
          <>
            <progress max={3} value={step + 1} />
            <strong>
              {step + 1} / 3 · {t(['Personal details', 'Business', 'Personalize'][step])}
            </strong>
          </>
        )}
        {error && <div role="alert">{error}</div>}
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault()
            if (register && step === 0 && password !== again) {
              fail(t('Passwords do not match'))
              return
            }
            if (register && step < 2) {
              fail('')
              go(step + 1)
              return
            }
            void submit(() =>
              authenticate(register ? '/auth/register' : '/auth/login', {
                email,
                password,
                ...(register ? { profile: form } : {}),
              }),
            )
          }}
        >
          {(!register || step === 0) && (
            <>
              {register && <Fields form={form} set={set} keys={['name', 'phone']} required />}
              <label className="field-label">
                {t('Email')}
                <input
                  name="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  autoComplete="username"
                  required
                />
              </label>
              <label className="field-label">
                {t('Password')}
                <input
                  name="password"
                  type="password"
                  minLength={10}
                  maxLength={128}
                  autoComplete={register ? 'new-password' : 'current-password'}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                {register && <small>{t('Use at least 10 characters')}</small>}
              </label>
              {register && (
                <label className="field-label">
                  {t('Confirm password')}
                  <input
                    type="password"
                    name="confirm"
                    required
                    value={again}
                    onChange={(e) => confirm(e.target.value)}
                  />
                </label>
              )}
            </>
          )}
          {register && step === 1 && (
            <Fields
              form={form}
              set={set}
              required
              keys={['shop', 'category', 'nature', 'address', 'city', 'gstin']}
            />
          )}
          {register && step === 2 && (
            <>
              <Choices
                form={form}
                set={(p) => {
                  set(p)
                  prefer(p.language)
                }}
              />
              <Fields form={form} set={set} keys={['goal']} />
            </>
          )}
          <Button disabled={busy}>
            {t(busy ? 'Connecting…' : register ? (step === 2 ? 'Create account' : 'Next') : 'Sign in')}
          </Button>
          {register && step > 0 && (
            <Button variant="secondary" type="button" onClick={() => go(step - 1)}>
              {t('Back')}
            </Button>
          )}
        </form>
        {google ? (
          <Button
            variant="secondary"
            onClick={async () => {
              try {
                const r = await fetch(baseUrl + '/auth/google/start', { method: 'POST' })
                if (!r.ok) throw Error('Invalid sign-in details')
                const x = await r.json()
                sessionStorage.setItem('state', x.state)
                sessionStorage.setItem('proof', x.proof)
                location.assign(x.url)
              } catch (e) {
                fail(problem(e))
              }
            }}
          >
            {t('Continue with Google')}
          </Button>
        ) : (
          <small className="subtle">{t('Google sign-in needs configuration')}</small>
        )}
        {!register && (
          <details>
            <summary>{t('Synthetic demo')}</summary>
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault()
                const key = String(new FormData(e.currentTarget).get('key'))
                void submit(() => login(id, owner, key))
              }}
            >
              <label className="field-label">
                {t('Merchant')}
                <select value={index} onChange={(e) => select(+e.target.value)}>
                  {merchants.map(([name], i) => (
                    <option value={i} key={name}>
                      {name}
                    </option>
                  ))}
                </select>
              </label>
              <small>{owner}</small>
              <label className="field-label">
                {t('Demo login key')}
                <input name="key" type="password" required minLength={32} autoComplete="off" />
              </label>
              <Button disabled={busy} className="auth-submit">
                {t('Sign in')}
              </Button>
            </form>
          </details>
        )}
      </section>
    </main>
  )
}
