import { t } from '../i18n'
import { useMutation } from '@tanstack/react-query'
import { Panel, Button } from '../components/ui'
import { request, useApi, type Run } from '../services/api'
import { PageHeader } from './shared'
import { AgentPanel, Activity, Loading } from './workspace'
export function ReportsPage() {
  const runs = useApi<Run[]>('/activity')
  const csv = useMutation({
    mutationFn: async () => {
      const url = URL.createObjectURL(await request<Blob>('/reports/transactions.csv'))
      const link = document.createElement('a')
      link.href = url
      link.download = 'arthos-synthetic-transactions.csv'
      link.click()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    },
  })
  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="REPORTS"
        title="Useful numbers, clearly presented."
        subtitle="Download the synthetic ledger or run a fresh financial analysis."
        actions={
          <Button disabled={csv.isPending} onClick={() => csv.mutate()}>
            {t('Download transactions CSV')}
          </Button>
        }
      />
      {csv.error && <p role="alert">{csv.error.message}</p>}
      <AgentPanel />
      <Panel title="Recent agent activity">
        {runs.data ? <Activity runs={runs.data} /> : <Loading queries={[runs]} />}
      </Panel>
    </div>
  )
}
