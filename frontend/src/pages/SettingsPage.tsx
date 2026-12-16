import { Languages } from '../Languages'
import { useOutletContext } from 'react-router-dom'
import { toast } from 'sonner'
import { Button, Panel } from '../components/ui'
import { useOwner, saveProfile, details, problem } from '../services/owner'
import { useApi, logout } from '../services/api'
import { t } from '../i18n'
import { useTheme } from '../theme'
import { Loading } from './workspace'
export function SettingsPage() {
  const edit = useOutletContext<() => void>()
  const owner = useOwner(),
    integrations = useApi<Record<string, string>>('/integrations')
  const { preference, setTheme } = useTheme()
  if (!owner.data || !integrations.data) return <Loading queries={[owner, integrations]} />
  const p = owner.data
  const update = (v: Partial<typeof p>) =>
    void saveProfile({ ...details(p), ...v })
      .then(() => toast.success(t('Saved')))
      .catch((e) => toast.error(problem(e)))
  return (
    <div className="page-stack">
      <h1>{t('Your workspace preferences.')}</h1>
      <div className="settings-grid">
        {[
          [t('Account'), p.name, p.email],
          [t('Business'), p.shop, p.address, p.category, p.city],
        ].map(([title, name, ...items]) => (
          <Panel title={title} key={title}>
            <div className="stack pad">
              <strong>{name}</strong>
              <p>{items.filter(Boolean).join(' · ')}</p>
              <Button variant="secondary" onClick={edit}>
                {t('Edit profile')}
              </Button>
            </div>
          </Panel>
        ))}
        <Panel title={t('Preferences')}>
          <div className="stack pad">
            <label className="row between">
              {t('Language')}
              <Languages onChange={(language) => update({ language })} />
            </label>
            <label className="row between">
              {t('Appearance')}
              <select
                className="select-compact"
                value={preference}
                onChange={(e) => setTheme(e.target.value as typeof preference)}
              >
                {['Light', 'Dark', 'System'].map((x) => (
                  <option key={x} value={x.toLowerCase()}>
                    {t(x)}
                  </option>
                ))}
              </select>
            </label>
            <label className="row between">
              {t('Notifications')}
              <input
                type="checkbox"
                checked={p.notify}
                onChange={(e) => update({ notify: e.target.checked })}
              />
            </label>
            <label className="row between">
              {t('Voice playback')}
              <input
                type="checkbox"
                checked={p.voice}
                onChange={(e) => update({ voice: e.target.checked })}
              />
            </label>
          </div>
        </Panel>
        <Panel title={t('Integrations')}>
          <div className="pad stack">
            {[
              ['Gemini', integrations.data.gemini],
              ['Payments', integrations.data.payments],
              ['Reminders', integrations.data.reminders],
              ['Voice', 'Browser speech'],
            ].map(([k, v]) => (
              <div key={k} className="row between">
                <b>{t(k)}</b>
                {t(v)}
              </div>
            ))}
          </div>
        </Panel>
        <Panel title={t('Security')}>
          <div className="pad row">
            {p.password_enabled && (
              <Button variant="secondary" onClick={edit}>
                {t('Change password')}
              </Button>
            )}
            <Button onClick={logout}>{t('Sign out')}</Button>
          </div>
        </Panel>
      </div>
    </div>
  )
}
