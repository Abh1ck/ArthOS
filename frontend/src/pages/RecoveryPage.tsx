import { Working, ExecutionLine } from '../components/Team'
import { t } from '../i18n'
import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Panel, Button } from '../components/ui'
import { chat, useApi, money } from '../services/api'
import type { Language } from '../types'
import { PageHeader } from './shared'
import { AgentPanel, Grid, Loading } from './workspace'

import { Reminder } from '../components/Reminder'
import { useLocale } from '../i18n'
export type Recovery = {
  explanation: string
  priorities: {
    invoice_id: string
    invoice_number: string
    customer_name: string
    days_overdue: number
    outstanding_paise: number
    open_promise_count: number
  }[]
  promises: {
    invoice_id: string
    promised_for: string
    promised_amount_paise: number
    status: string
    notes: string
  }[]
}
export function RecoveryPage() {
  const q = useApi<Recovery>('/analysis/recovery')
  const [search, set] = useState('')
  const preferred = useLocale((s) => s.language)
  const [override, language] = useState<Language>()
  const lang = override ?? preferred
  const draft = useMutation({
    mutationFn: (id: string) => chat('Draft reminder', lang, undefined, 'recovery', id),
  })
  if (!q.data) return <Loading queries={[q]} />
  const { priorities, promises } = q.data
  return (
    <div className="page-stack">
      <PageHeader eyebrow="PAYMENT RECOVERY" title="Bring dues back in view." subtitle={q.data.explanation} />
      <div className="synthetic-note">
        {t('Draft only · Requires human review · No messages, calls or payment posting')}
      </div>
      {draft.isPending && <Working surface="draft"/>}
      {draft.error && <p role="alert">{draft.error.message}</p>}
      {draft.data && (
        <Panel title="Draft review">
          <p className="voice-response">{draft.data.answer}</p>
          <ExecutionLine runs={draft.data.executions}/>
          <Link className="button button-secondary" to="/approvals">
            {t('Review approvals')}
          </Link>
        </Panel>
      )}
      <Reminder />
      <Panel title="Overdue customers · oldest first">
        <div className="filter-toolbar">
          <label className="search-field">
            <input
              placeholder={t('Customer or invoice')}
              aria-label={t('Customer or invoice')}
              onChange={(e) => set(e.target.value)}
            />
          </label>
          <select
            className="select-compact"
            value={lang}
            aria-label={t('Reminder language')}
            onChange={(e) => language(e.target.value as Language)}
          >
            <option value="English">{t('English')}</option>
            <option value="Hindi">{t('Hindi')}</option>
            <option value="Kannada">{t('Kannada')}</option>
          </select>
        </div>
        <Grid
          labels={['Customer', 'Invoice', 'Days late', 'Outstanding', 'Promises', 'Action']}
          rows={priorities
            .filter((p) => (p.customer_name + p.invoice_number).toLowerCase().includes(search.toLowerCase()))
            .map((p) => [
              p.customer_name,
              p.invoice_number,
              p.days_overdue,
              money(p.outstanding_paise),
              p.open_promise_count,
              <Button key="action" disabled={draft.isPending} onClick={() => draft.mutate(p.invoice_id)}>
                {draft.isPending ? t('Preparing…') : t('Draft for approval')}
              </Button>,
            ])}
        />
      </Panel>
      <Panel title="Synthetic promises · uncertain">
        <Grid
          labels={['Invoice', 'Promised for', 'Amount', 'Status', 'Scenario']}
          rows={promises.map((p) => [
            priorities.find((i) => i.invoice_id === p.invoice_id)?.invoice_number || p.invoice_id,
            p.promised_for.slice(0, 10),
            money(p.promised_amount_paise),
            p.status,
            p.notes,
          ])}
        />
      </Panel>
      <AgentPanel agent="recovery" />
    </div>
  )
}
