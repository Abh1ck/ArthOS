import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { ArrowDownRight, ArrowUpRight, CircleHelp } from 'lucide-react'
import { formatINR } from '../lib/finance'

import { t } from '../i18n'
export function Button({
  children,
  variant = 'primary',
  className = '',
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'secondary' | 'quiet' | 'danger' }) {
  return (
    <button className={`button button-${variant} ${className}`} {...props}>
      {children}
    </button>
  )
}

export function Panel({
  children,
  title,
  action,
  className = '',
}: {
  children: ReactNode
  title?: string
  action?: ReactNode
  className?: string
}) {
  return (
    <section className={`panel ${className}`}>
      {(title || action) && (
        <header className="panel-header">
          {title && <h2>{t(title)}</h2>}
          {action}
        </header>
      )}
      {children}
    </section>
  )
}

export function Metric({
  label,
  value,
  note,
  change,
  icon,
  tone = 'default',
}: {
  label: string
  value: number | string
  note?: string
  change?: string
  icon?: ReactNode
  tone?: 'default' | 'warning'
}) {
  return (
    <article className={`metric ${tone === 'warning' ? 'metric-warning' : ''}`}>
      <div className="metric-top">
        <span>{t(label)}</span>
        {icon ?? <CircleHelp size={15} />}
      </div>
      <strong>{typeof value === 'number' ? formatINR(value) : value}</strong>
      <div className="metric-note">
        {change && (
          <span className={change.startsWith('-') ? 'negative' : 'positive'}>
            {change.startsWith('-') ? <ArrowDownRight size={14} /> : <ArrowUpRight size={14} />}
            {change}
          </span>
        )}
        {note && <span>{t(note)}</span>}
      </div>
    </article>
  )
}

export function Status({ children }: { children: string }) {
  const kind = children.toLowerCase().replaceAll(' ', '-')
  return <span className={`status status-${kind}`}>{t(children)}</span>
}

export function EmptyState({ title, detail }: { title: string; detail: string }) {
  return (
    <div className="empty-state">
      <strong>{t(title)}</strong>
      <span>{t(detail)}</span>
    </div>
  )
}
