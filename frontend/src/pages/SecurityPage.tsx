import { t } from '../i18n'
import { useMutation } from '@tanstack/react-query'
import { Button, Panel } from '../components/ui'
import { money, request, useApi } from '../services/api'
import { PageHeader } from './shared'
import { AgentPanel, Grid, Loading } from './workspace'
import { Findings, type Evidence } from './ReconciliationPage'
type Receipt = {
  id: string
  extracted_amount_paise: number
  extracted_reference: string
  repeated: boolean
  review: { review_result: string }
}
export function SecurityPage() {
  const q = useApi<{
    alerts: { receipt_id: string | null; severity: string; alert_type: string; status: string }[]
    receipts: Receipt[]
    summary: { open_alert_count: number }
  }>('/analysis/security')
  const status = useApi<{ gemini: string }>('/integrations')
  const check = useMutation({
    mutationFn: async (body: File | object) => {
      if (body instanceof File && body.size > 2000000) throw Error('Maximum image size is 2 MB')
      return request<Evidence>(body instanceof File ? '/receipts/extract?synthetic=true' : '/payments/lookup', body)
    },
  })
  if (!q.data || !status.data) return <Loading queries={[q, status]} />
  const configured = status.data.gemini === 'configured'
  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="PAYMENT SECURITY"
        title="Review receipts with care."
        subtitle="All claims remain unverified. A screenshot or demo match is never bank confirmation."
      />
      <Panel title="Compare a claim">
        <form
          className="filter-toolbar"
          onSubmit={(e) => {
            e.preventDefault()
            const f = new FormData(e.currentTarget)
            check.mutate({
              reference: f.get('ref'),
              amount_paise: Math.round(Number(f.get('amount')) * 100),
              claimed_date: f.get('date') || null,
              claimed_status: f.get('status') || null,
            })
          }}
        >
          <label className="field-label">
            {t('Reference')}
            <input required name="ref" maxLength={160} />
          </label>
          <label className="field-label">
            {t('Amount ₹')}
            <input required name="amount" type="number" step=".01" min=".01" />
          </label>
          <label className="field-label">
            {t('Date')}
            <input type="date" name="date" />
          </label>
          <label className="field-label">
            {t('Claimed status')}
            <input name="status" maxLength={50} />
          </label>
          <Button disabled={check.isPending}>{t('Check claim')}</Button>
        </form>
        <label className="field-label">
          {configured
            ? t('Send a synthetic JPEG or PNG to Gemini for extraction · 2 MB maximum')
            : t('Image extraction unavailable · configure Gemini or enter manually')}
          <input
            type="file"
            disabled={!configured || check.isPending}
            accept="image/jpeg,image/png"
            onChange={(e) => {
              const file = e.target.files?.[0]
              e.target.value = ''
              check.reset()
              if (file && window.confirm(t('Send this synthetic receipt to Gemini? Never upload personal data.'))) {
                check.mutate(file)
              }
            }}
          />
        </label>
        {check.isPending && <p>{t('Checking…')}</p>}
        {check.error && <p role="alert">{t(check.error.message)}</p>}
        {check.data && <Findings result={check.data} />}
      </Panel>
      <Panel title={t('Open alerts') + ' · ' + q.data.summary.open_alert_count}>
        <Grid
          labels={['Reference', 'Claim', 'Comparison', 'Reuse', 'Alerts', 'Action']}
          rows={q.data.receipts.map((r) => [
            r.extracted_reference || r.id,
            money(r.extracted_amount_paise),
            r.review.review_result.replaceAll('_', ' '),
            r.repeated ? t('Repeated') : '—',
            q.data.alerts
              .filter((a) => a.receipt_id === r.id)
              .map((a) => [t(a.alert_type.replaceAll('_', ' ')), t(a.severity), t(a.status)].join(' · '))
              .join(', ') || '—',
            <Button
              key="action"
              disabled={!r.extracted_reference || check.isPending}
              onClick={() =>
                check.mutate({ reference: r.extracted_reference, amount_paise: r.extracted_amount_paise })
              }
            >
              {t('Analyze')}
            </Button>,
          ])}
        />
      </Panel>
      <AgentPanel agent="security" />
    </div>
  )
}
