import { Languages } from '../Languages'
import { useState, useEffect, useRef } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Brand } from '../components/Marks'
import { ThemeToggle } from '../components/ThemeToggle'
import { Button } from '../components/ui'
import { Choices, Fields } from '../components/Owner'
import { authenticate, authResponse, empty, problem, type GoogleLink } from '../services/owner'
import { t, useLocale, prefer } from '../i18n'
import { baseUrl, beginSession, login } from '../services/api'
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
  const [callback] = useState(() => {
    if (path !== '/oauth/callback') return null
    const query = new URLSearchParams(location.search)
    const state = sessionStorage.getItem('state')
    return !!(state && sessionStorage.getItem('proof') && query.get('state') === state && query.get('code'))
  })
  const [error, fail] = useState(callback === false ? t('Invalid sign-in attempt')
    : route.state?.invalid ? t('Invalid sign-in details') : ''),
    [busy, wait] = useState(callback === true),
    [google, enable] = useState<'loading' | 'ready' | 'disabled' | 'offline'>('loading'),
    [link, setLink] = useState<GoogleLink>()
  async function checkGoogle() {
    enable('loading')
    try {
      const response = await fetch(baseUrl + '/auth/google', { cache: 'no-store' })
      if (!response.ok) throw Error()
      const config = await response.json()
      enable(config.enabled ? 'ready' : 'disabled')
    } catch {
      enable('offline')
    }
  }
  const started = useRef(false)
  useEffect(() => {
    if (started.current) return
    started.current = true
    void checkGoogle()
    if (path === '/oauth/callback') {
      const query = new URLSearchParams(location.search)
      const state = sessionStorage.getItem('state'),
        proof = sessionStorage.getItem('proof')
      sessionStorage.removeItem('state')
      sessionStorage.removeItem('proof')
      window.history.replaceState({}, '', '/login')
      if (callback) {
        void authResponse('/auth/google/finish', { state, proof, code: query.get('code'), language })
          .then((result) => {
            if (result.link_ticket) {
              setLink(result)
              setEmail(result.email)
              return
            }
            if (!result.access_token || !result.expires_in) throw Error('Invalid sign-in attempt')
            beginSession(result)
            navigate('/dashboard', { replace: true, state: { onboarding: result.onboarding } })
          })
          .catch((e) => fail(problem(e)))
          .finally(() => wait(false))
      }
    }
  }, [navigate, path, language, callback])
  async function submit(action: () => Promise<void>) {
    wait(true)
    fail('')
    try {
      await action()
      navigate('/dashboard', { replace: true })
    } catch (e) {
      if (register) go(0)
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
        {link && <p>{t('Confirm your existing password to link this Google account.')}</p>}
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
              authenticate(link ? '/auth/google/link' : register ? '/auth/register' : '/auth/login', {
                ...(link ? { ticket: link.link_ticket } : {}),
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
                  readOnly={!!link}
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
            {t(busy ? 'Connecting…' : link ? 'Link Google and sign in' : register ? (step === 2 ? 'Create account' : 'Next') : 'Sign in')}
          </Button>
          {register && step > 0 && (
            <Button variant="secondary" type="button" onClick={() => go(step - 1)}>
              {t('Back')}
            </Button>
          )}
        </form>
        {link ? (
          <Button variant="secondary" onClick={() => navigate('/login', { replace: true })}>
            {t('Cancel')}
          </Button>
        ) : google === 'ready' ? (
          <Button
            variant="secondary"
            disabled={busy}
            onClick={async () => {
              wait(true)
              try {
                const x = await authResponse('/auth/google/start', {})
                sessionStorage.setItem('state', x.state)
                sessionStorage.setItem('proof', x.proof)
                location.assign(x.url)
              } catch (e) {
                wait(false)
                fail(problem(e))
              }
            }}
          >
            {t('Continue with Google')}
          </Button>
        ) : google === 'offline' ? (
          <Button variant="secondary" onClick={checkGoogle}>{t('Retry Google sign-in check')}</Button>
        ) : (
          <small className="subtle">{t(google === 'loading' ? 'Connecting…' : 'Google sign-in needs configuration')}</small>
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
