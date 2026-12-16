import { useState } from 'react'
import { toast } from 'sonner'
import { cache, request, useApi, money } from '../services/api'
import { problem } from '../services/owner'
import { t } from '../i18n'
import { Button } from './ui'
type Due = { id: string; name: string; number: string; due: number }
type Preview = {
  id: string
  customer: string
  number: string
  amount_paise: number
  kind: string
  balance: number
  reference: string
  method: string
}
export function Payment({
  query = '',
  initial = '',
  close,
}: {
  query?: string
  initial?: string
  close: () => void
}) {
  const q = useApi<Due[]>('/dues')
  const [search, set] = useState(initial)
  const [preview, show] = useState<Preview>(),
    [error, fail] = useState(''),
    [busy, wait] = useState(false)
  const list = q.data?.filter((x) => (x.name + ' ' + x.number).toLowerCase().includes(search.toLowerCase()))
  return (
    <section className="stack pay pad">
      <div className="row between">
        <strong>{t('Unpaid invoices')}</strong>
        <Button variant="quiet" onClick={close}>
          {t('Close')}
        </Button>
      </div>
      {error && <div role="alert">{error}</div>}
      {preview ? (
        <>
          <p>
            {preview.customer} · {preview.number} · {preview.reference} · {t(preview.method)}
          </p>
          <strong>
            {money(preview.amount_paise)} / {money(preview.balance)}
          </strong>
          <p>
            {t(
              preview.kind === 'manual' ? 'Manual receipt · updates cash' : 'Reported claim · stays pending',
            )}
          </p>
          <Button
            disabled={busy}
            onClick={async () => {
              wait(true)
              try {
                await request('/payments/' + preview.id + '/confirm', { confirm: true })
                await cache.invalidateQueries()
                toast.success(t('Payment recorded'))
                close()
              } catch (e) {
                fail(problem(e))
              } finally {
                wait(false)
              }
            }}
          >
            {t('Confirm entry')}
          </Button>
          <Button variant="secondary" onClick={() => show(undefined)}>
            {t('Back')}
          </Button>
        </>
      ) : (
        <>
          <input
            className="entry"
            aria-label={t('Customer or invoice')}
            placeholder={t('Customer or invoice')}
            value={search}
            onChange={(e) => set(e.target.value)}
          />
          {q.error ? (
            <Button onClick={() => void q.refetch()}>{t('Retry')}</Button>
          ) : !list ? (
            <p>{t('Loading…')}</p>
          ) : !list.length ? (
            <p>{t('No matching records')}</p>
          ) : (
            <form
              className="stack"
              onSubmit={async (e) => {
                e.preventDefault()
                fail('')
                wait(true)
                const { amount, ...data } = Object.fromEntries(new FormData(e.currentTarget))
                try {
                  show(
                    await request<Preview>('/payments/preview', {
                      ...data,
                      amount_paise: Math.round(Number(amount) * 100),
                    }),
                  )
                } catch (e) {
                  fail(problem(e))
                } finally {
                  wait(false)
                }
              }}
            >
              <select
                className="entry"
                key={search}
                name="invoice_id"
                aria-label={t('Choose an invoice')}
                required
                defaultValue=""
              >
                <option value="">{t('Choose an invoice')}</option>
                {list.map((x) => (
                  <option key={x.id} value={x.id}>
                    {x.name} · {x.number} · {money(x.due)}
                  </option>
                ))}
              </select>
              <select name="kind" className="entry" aria-label={t('Record payment')}>
                <option value="reported">{t('Reported claim · stays pending')}</option>
                <option value="manual">{t('Manual receipt · updates cash')}</option>
              </select>
              <select className="entry" name="method" aria-label={t('Method')}>
                {['cash', 'upi', 'card', 'bank_transfer'].map((m) => (
                  <option key={m} value={m}>
                    {t(m)}
                  </option>
                ))}
              </select>
              <label>
                {t('Amount ₹')}
                <input
                  className="entry"
                  required
                  name="amount"
                  type="number"
                  min=".01"
                  step=".01"
                  defaultValue={query.match(/[0-9]+(?:\.[0-9]+)?/)?.[0]}
                />
              </label>
              <label>
                {t('Reference')}
                <input className="entry" required name="reference" minLength={3} maxLength={80} />
              </label>
              <Button disabled={busy}>{t('Preview')}</Button>
            </form>
          )}
        </>
      )}
      <small>{t('No bank verification')}</small>
    </section>
  )
}
