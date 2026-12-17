import { useEffect, useState } from 'react'
import { Phone, Mail, MessageSquare } from 'lucide-react'
import { money, request, useApi, cache } from '../services/api'
import { problem } from '../services/owner'
import { t, languages, locales, useLocale } from '../i18n'
import { Panel, Button, Status } from './ui'
import { Grid } from '../pages/workspace'
import type { Language } from '../types'

type Receipt = {
  occurred_at: string
  provider_reference: string | null
  amount_paise: number
  status: string
}
function CustomerHistory({ invoice }: { invoice: string }) {
  const q = useApi<Receipt[]>('/dues/' + invoice + '/history')
  return (
    <details className="wide">
      <summary>{t('Customer payment history')}</summary>
      {q.error ? (
        <Button type="button" onClick={() => void q.refetch()}>
          {t('Retry')}
        </Button>
      ) : !q.data ? (
        t('Loading…')
      ) : (
        <Grid
          labels={['Date', 'Reference', 'Amount', 'Status']}
          rows={q.data.map((p) => [
            p.occurred_at.slice(0, 10),
            p.provider_reference || '—',
            money(p.amount_paise),
            p.status,
          ])}
        />
      )}
    </details>
  )
}

type Due = {
  id: string
  name: string
  number: string
  language: Language
  phone?: string
  email?: string
  consent: boolean
  due: number
}
type Schedule = {
  id: string
  name: string
  number: string
  channel: string
  when: string
  next_at?: string
  status: string
  notes: string
  promise?: string
  draft: string
}
type Proposal = { stop: boolean; proposed?: string }
export function Reminder() {
  useEffect(() => {
    if (location.hash === '#reminders') document.getElementById('reminders')?.focus()
  }, [])
  const dues = useApi<Due[]>('/dues'),
    history = useApi<Schedule[]>('/reminders')
  const [id, select] = useState(''),
    [channel, choose] = useState('sms'),
    [lang, set] = useState<Language>('English')
  const [result, show] = useState(''),
    [busy, wait] = useState(false),
    [reply, answer] = useState(''),
    [proposal, offer] = useState<Proposal>(),
    [promise, agree] = useState('')
  const item = dues.data?.find((x) => x.id === id)
  const contact = channel === 'email' ? item?.email : item?.phone
  const ref = item ? item.number + ' · ' + money(item.due) : ''
  const draft = {
    English:
      'Hello, this is an automated reminder about ' +
      ref +
      '. Could you suggest a convenient date to pay? Please let us know if you prefer no further contact.',
    Hindi:
      'नमस्ते, यह ' +
      ref +
      ' के लिए स्वचालित अनुस्मारक है। भुगतान के लिए कौन सी तारीख सुविधाजनक है? यदि आगे संपर्क नहीं चाहते तो कृपया बताएं।',
    Kannada:
      'ನಮಸ್ಕಾರ, ಇದು ' +
      ref +
      ' ಕುರಿತ ಸ್ವಯಂಚಾಲಿತ ಜ್ಞಾಪನೆ. ಪಾವತಿಗೆ ಯಾವ ದಿನ ಅನುಕೂಲ? ಮತ್ತೆ ಸಂಪರ್ಕ ಬೇಡವಾದರೆ ತಿಳಿಸಿ.',
  }[lang]
  async function run(action: () => Promise<void>) {
    wait(true)
    show('')
    try {
      await action()
    } catch (e) {
      show(problem(e))
    } finally {
      wait(false)
    }
  }
  async function refresh() {
    await cache.invalidateQueries({
      predicate: (q) => /^\/(reminders|approvals)/.test(String(q.queryKey[0])),
    })
    show(t('Saved'))
  }
  return (
    <Panel title={t('Reminders')}>
      <div className="stack pad">
        <p>
          {t('Provider unavailable')} · {t('Unsent drafts only')}
        </p>
        <select
          className="entry"
          id="reminders"
          aria-label={t('Choose an invoice')}
          value={id}
          onChange={(e) => {
            select(e.target.value)
            set(dues.data?.find((x) => x.id === e.target.value)?.language || 'English')
            agree('')
            offer(undefined)
            answer('')
            show('')
          }}
        >
          <option value="">{t('Choose an invoice')}</option>
          {dues.data?.map((x) => (
            <option key={x.id} value={x.id}>
              {x.name} · {x.number} · {money(x.due)}
            </option>
          ))}
        </select>
        {dues.error || history.error ? (
          <Button
            onClick={() => {
              void dues.refetch()
              void history.refetch()
            }}
          >
            {t('Retry')}
          </Button>
        ) : (
          dues.data?.length === 0 && t('No matching records')
        )}
        {item && (
          <form
            key={id}
            className="schedule"
            onSubmit={(e) => {
              e.preventDefault()
              const data = Object.fromEntries(new FormData(e.currentTarget))
              void run(async () => {
                await request('/reminders', {
                  ...data,
                  notes:
                    channel === 'phone' && reply
                      ? [data.notes, reply].filter(Boolean).join(' · ')
                      : data.notes,
                  invoice_id: id,
                  language: lang,
                  channel,
                  promise: promise || null,
                  interval_days: Number(data.interval_days),
                  limit: Number(data.limit),
                })
                select('')
                await refresh()
              })
            }}
          >
            <CustomerHistory invoice={id} />
            <div className="wide row">
              {[Phone, MessageSquare, Mail].map((Icon, i) => {
                const value = ['phone', 'sms', 'email'][i]
                return (
                  <Button
                    type="button"
                    key={value}
                    variant={value === channel ? 'primary' : 'secondary'}
                    aria-pressed={value === channel}
                    onClick={() => choose(value)}
                  >
                    <Icon size={16} />
                    {t(['Phone', 'SMS', 'Email'][i])}
                  </Button>
                )
              })}
            </div>
            <strong>
              {item.consent && t('Consent recorded') + ' · '}
              {item.consent ? contact || t('Contact unavailable') : t('Consent required')}
            </strong>
            <label>
              {t('Language')}
              <select className="entry" value={lang} onChange={(e) => set(e.target.value as Language)}>
                {languages.map((l) => (
                  <option key={l} value={l}>
                    {t(l)}
                  </option>
                ))}
              </select>
            </label>
            <label className="wide">
              {t('Draft review')}
              <textarea
                className="entry"
                rows={4}
                lang={locales[lang]}
                name="draft"
                key={lang}
                defaultValue={draft}
                minLength={4}
                required
                maxLength={1000}
              />
            </label>
            <label>
              {t('Schedule')} · 09–18 IST
              <input name="when" id="reminder-when" className="entry" type="datetime-local" required />
            </label>
            <div className="row">
              {[1, 3, 5, 7].map((d) => (
                <Button
                  type="button"
                  key={d}
                  variant="secondary"
                  onClick={() => {
                    const input = document.getElementById('reminder-when') as HTMLInputElement
                    input.value =
                      new Date(Date.now() + d * 86400000 + 19800000).toISOString().slice(0, 10) + 'T10:00'
                  }}
                >
                  +{d}d
                </Button>
              ))}
            </div>
            <label>
              {t('Repeat every (days) · 0 once')}
              <input
                name="interval_days"
                type="number"
                className="entry"
                required
                min={0}
                max={365}
                defaultValue={0}
              />
            </label>
            <label>
              {t('Attempt limit')}
              <input name="limit" className="entry" required type="number" min={1} max={5} defaultValue={1} />
            </label>
            <label>
              {t('Promised for')}
              <input className="entry" type="date" value={promise} onChange={(e) => agree(e.target.value)} />
            </label>
            <label className="wide">
              {t('Notes')}
              <input name="notes" className="entry" maxLength={500} />
            </label>
            {channel === 'phone' && (
              <div className="wide stack">
                <label>
                  {t('Call simulation · customer reply')}
                  <input
                    className="entry"
                    maxLength={500}
                    placeholder={t('Please do not share PINs or passwords.')}
                    value={reply}
                    onChange={(e) => {
                      answer(e.target.value)
                      offer(undefined)
                    }}
                  />
                </label>
                <Button
                  variant="secondary"
                  type="button"
                  disabled={!reply.trim() || busy}
                  onClick={() =>
                    void run(async () =>
                      offer(await request<Proposal>('/reminders/simulate', { response: reply })),
                    )
                  }
                >
                  {t('Preview')}
                </Button>
                {proposal &&
                  (proposal.stop ? (
                    <p>
                      {t('No further contact')} · {t('Thank you. We will stop here.')}
                    </p>
                  ) : proposal.proposed ? (
                    <Button
                      type="button"
                      onClick={() => {
                        agree(proposal.proposed || '')
                        ;(document.getElementById('reminder-when') as HTMLInputElement).value =
                          proposal.proposed + 'T10:00'
                      }}
                    >
                      {t('Promised for')} · {proposal.proposed}
                    </Button>
                  ) : (
                    t('Please confirm a date')
                  ))}
              </div>
            )}
            <Button disabled={!item.consent || !contact || busy || proposal?.stop}>
              {t('Draft for approval')}
            </Button>
          </form>
        )}
        <p role="status">{result}</p>
        {history.data?.map((h) => (
          <div key={h.id} className="stack">
            <strong>
              {h.name} · {h.number} · {t(h.channel)}
            </strong>
            <Status>{h.status}</Status>
            <time>
              {new Date(h.next_at || h.when).toLocaleString(locales[useLocale.getState().language], {
                timeZone: 'Asia/Kolkata',
              })}{' '}
              IST
            </time>
            <p>{h.draft}</p>
            <p>
              {h.promise} {h.notes}
            </p>
            {['pending', 'scheduled'].includes(h.status) && (
              <Button
                disabled={busy}
                variant="secondary"
                onClick={() =>
                  void run(async () => {
                    await request('/reminders/' + h.id + '/cancel', {})
                    await refresh()
                  })
                }
              >
                {t('Cancel')}
              </Button>
            )}
          </div>
        ))}
      </div>
    </Panel>
  )
}
