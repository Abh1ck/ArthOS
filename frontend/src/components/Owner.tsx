import { useEffect, useRef, useState } from 'react'
import { X, Camera } from 'lucide-react'
import { toast } from 'sonner'
import { motion } from 'motion/react'
import { t } from '../i18n'
import { Button } from './ui'
import { request, cache, logout, beginSession, type Token } from '../services/api'
import { fields, saveProfile, details, type Details, type Owner, problem } from '../services/owner'

export function Fields({
  form,
  set,
  keys,
  required = false,
}: {
  form: Details
  set: (v: Details) => void
  keys: (keyof typeof fields)[]
  required?: boolean
}) {
  return (
    <>
      {keys.map((k) => (
        <label key={k} className="field-label">
          {t(fields[k])}
          <input
            value={form[k]}
            name={k}
            required={(required && !['gstin', 'goal'].includes(k)) || ['name', 'shop'].includes(k)}
            type={k === 'phone' ? 'tel' : 'text'}
            pattern={k === 'phone' ? '[+]?[0-9]{7,15}' : k === 'gstin' ? '[A-Z0-9]{15}' : undefined}
            onChange={(e) => set({ ...form, [k]: e.target.value })}
          />
        </label>
      ))}
    </>
  )
}
export function Choices({ form, set }: { form: Details; set: (v: Details) => void }) {
  return (
    <>
      <label className="row between">
        {t('Language')}
        <select
          className="select-compact"
          value={form.language}
          onChange={(e) => set({ ...form, language: e.target.value as Details['language'] })}
        >
          <option value="English">English</option>
          <option value="Hindi">हिन्दी</option>
          <option value="Kannada">ಕನ್ನಡ</option>
        </select>
      </label>
      {(['notify', 'voice'] as const).map((k) => (
        <label className="row between" key={k}>
          {t(k === 'notify' ? 'Notifications' : 'Voice playback')}
          <input
            type="checkbox"
            checked={form[k]}
            onChange={(e) => set({ ...form, [k]: e.target.checked })}
          />
        </label>
      ))}
    </>
  )
}
export function Avatar({ owner }: { owner: Owner }) {
  return owner.avatar ? (
    <img className="owner-face" alt="" src={owner.avatar} />
  ) : (
    <span className="owner-face">
      {owner.name
        ?.split(/\s+/)
        .slice(0, 2)
        .map((w) => w[0])
        .join('')
        .toUpperCase()}
    </span>
  )
}
export function Drawer({ owner, close }: { owner: Owner; close: () => void }) {
  const ref = useRef<HTMLDialogElement>(null)
  const [form, set] = useState(() => details(owner)),
    [busy, wait] = useState(false),
    [error, fail] = useState('')
  const dirty = JSON.stringify(form) !== JSON.stringify(details(owner))
  const dismiss = () => {
    if (!busy && (!dirty || confirm(t('Discard unsaved changes?')))) close()
  }
  useEffect(() => {
    const d = ref.current!
    d.showModal()
    return () => d.close()
  }, [])
  useEffect(() => {
    const check = (e: BeforeUnloadEvent) => {
      if (dirty) e.preventDefault()
    }
    window.addEventListener('beforeunload', check)
    return () => window.removeEventListener('beforeunload', check)
  }, [dirty])
  async function act(fn: () => Promise<unknown>) {
    wait(true)
    fail('')
    try {
      await fn()
      toast.success(t('Saved'))
    } catch (e) {
      fail(problem(e))
    } finally {
      wait(false)
    }
  }
  function picture(file?: File) {
    void act(async () => {
      await request('/profile/avatar', file ?? new File([], 'remove', { type: 'application/x-remove' }))
      await cache.invalidateQueries({ queryKey: ['/profile'] })
    })
  }
  return (
    <motion.dialog
      ref={ref}
      className="drawer"
      aria-label={t('Profile')}
      initial={{ x: '100%' }}
      animate={{ x: 0 }}
      exit={{ x: '100%' }}
      transition={{ duration: 0.22 }}
      onCancel={(e) => {
        e.preventDefault()
        dismiss()
      }}
      onClick={(e) => {
        if (e.target === ref.current) dismiss()
      }}
    >
      <div className="stack pad">
        <div className="row between">
          <h2>{t('Profile')}</h2>
          <button className="icon-button" aria-label={t('Close')} onClick={dismiss}>
            <X />
          </button>
        </div>
        <div className="row">
          <Avatar owner={owner} />
          <label className="button button-secondary">
            <Camera size={16} />
            {t('Change picture')}
            <input
              className="sr-only"
              disabled={busy}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              onChange={(e) => {
                if (e.target.files?.[0]) picture(e.target.files[0])
              }}
            />
          </label>
          {owner.avatar && (
            <Button variant="quiet" disabled={busy} onClick={() => picture()}>
              {t('Remove picture')}
            </Button>
          )}
        </div>
        {error && <p role="alert">{error}</p>}
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault()
            void act(async () => {
              const p = await saveProfile(form)
              set(details(p))
            })
          }}
        >
          <label className="field-label">
            {t('Email')}
            <input value={owner.email} readOnly />
          </label>
          <Fields
            form={form}
            set={set}
            keys={['name', 'phone', 'shop', 'category', 'nature', 'address', 'city', 'gstin', 'goal']}
          />
          <Choices form={form} set={set} />
          <Button disabled={!dirty || busy}>{t('Save changes')}</Button>
        </form>
        {owner.password_enabled && (
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault()
              const f = e.currentTarget
              void act(async () => {
                const data = await request<Token>('/auth/password', Object.fromEntries(new FormData(f)))
                beginSession(data)
                f.reset()
              })
            }}
          >
            <h3>{t('Change password')}</h3>
            {['current', 'password'].map((k) => (
              <label key={k} className="field-label">
                {t(k === 'current' ? 'Current password' : 'New password')}
                <input required type="password" minLength={10} name={k} />
              </label>
            ))}
            <Button disabled={busy} variant="secondary">
              {t('Change password')}
            </Button>
          </form>
        )}
        <Button
          variant="danger"
          onClick={() => {
            if (!dirty || confirm(t('Discard unsaved changes?'))) logout()
          }}
        >
          {t('Sign out')}
        </Button>
      </div>
    </motion.dialog>
  )
}
