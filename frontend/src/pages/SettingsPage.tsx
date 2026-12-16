import { Button, Panel } from '../components/ui'
import { logout, useApi, type Me } from '../services/api'
import { PageHeader } from './shared'
import { Grid, Loading } from './workspace'
import { ThemeToggle } from '../components/ThemeToggle'
export function SettingsPage() {
  const me = useApi<Me>('/me')
  const integrations = useApi<Record<string, string>>('/integrations')
  if (!me.data || !integrations.data) return <Loading queries={[me, integrations]} />
  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="SETTINGS"
        title="Your workspace preferences."
        subtitle="Read-only synthetic profile · Sign in again to switch merchants."
        actions={<ThemeToggle />}
      />
      <Panel title={me.data.merchant.name}>
        <Grid
          labels={['Profile', 'Value']}
          rows={[
            ['User', me.data.user.email],
            ['Access', me.data.user.role],
            ['Timezone', me.data.merchant.timezone],
            ['Language', me.data.merchant.language],
          ]}
        />
        <Button onClick={logout}>Sign out or switch merchant</Button>
      </Panel>
      <Panel title="Integrations">
        <Grid labels={['Service', 'Status']} rows={Object.entries(integrations.data)} />
      </Panel>
    </div>
  )
}
