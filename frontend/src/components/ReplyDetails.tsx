import { t } from '../i18n'

export function ReplyDetails({ rows }: { rows?: string[] }) {
  if (!rows?.length) return null
  return <details className="reply-details">
    <summary>{t('Financial details')}</summary>
    {rows.map((row, index) => <p key={index}>{row}</p>)}
  </details>
}
