import { useEffect, useState } from 'react'
import { t } from '../i18n'
import { useWork, type ChatSurface, type Execution } from '../services/work'
import { specialists } from '../specialists'
import { Mark } from './Marks'

export function Team({ selected, select }: { selected?: number; select?: (i: number) => void }) {
  const [current, set] = useState(0)
  const index = selected ?? current
  const change = select ?? set
  const [, name, question, detail] = specialists[index]
  return <section className="team-atlas" aria-label={t('Team architecture')}>
    <div className="team-caption">{t('Team architecture')}</div>
    <div className="team-network" role="group" aria-label={t('Meet the team')}
      onKeyDown={e => {
        if (!['ArrowRight','ArrowLeft','ArrowUp','ArrowDown'].includes(e.key)) return
        e.preventDefault()
        const i = (index + (['ArrowRight','ArrowDown'].includes(e.key) ? 1 : 5)) % 6
        change(i)
        e.currentTarget.querySelectorAll('button')[i].focus()
      }}>
      <svg className="connections" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        {specialists.map(([id,,,,color], i) => {
          const x = i < 3 ? 0 : 100
          const y = (i % 3 + .5) * 100 / 3
          return <path key={id} d={'M50 50 C'+x+' 50 50 '+y+' '+x+' '+y} fill="none"
            stroke={index === i ? color : 'var(--border)'} strokeWidth={index === i ? 3 : 2} vectorEffect="non-scaling-stroke" />
        })}
      </svg>
      <div className="team-core"><Mark size={72} phase="idle"/><strong>Munshi</strong><small>{t('Coordinates the specialists')}</small></div>
      {specialists.map(([id,n,,d,color], i) =>
        <button key={id} aria-pressed={index === i} aria-label={t(n)} onClick={() => change(i)}
          style={{ '--agent': color } as React.CSSProperties}>
          <Mark index={i} size={50}/><span><strong>{t(n)}</strong><small>{t(d)}</small></span>
        </button>)}
    </div>
    {!select && <div className="team-example" aria-live="polite">
      <strong>{t(name)}</strong><span>{t('Example question')} · {t(question)}</span><small>{t(detail)}</small>
    </div>}
  </section>
}

export function ExecutionLine({ runs }: { runs?: Execution[] }) {
  if (!runs?.length) return null
  return <div className="execution-line">
    {runs.map(({ agent, status }, i) => {
      const index = specialists.findIndex(([slug]) => slug === agent)
      if (index < 0) return null
      return <span key={i}><Mark index={index} size={22}/>{t(specialists[index][1])} · {t(status === 'succeeded' ? 'Succeeded' : status === 'failed' ? 'Failed' : status)}</span>
    })}
  </div>
}

export function Working({ surface }: { surface: ChatSurface }) {
  const jobs = useWork(s => s.jobs)
  const names = [...new Set(Object.values(jobs).flatMap(job => job.surface === surface ? job.names : []))]
  return <div role="status"><ExecutionLine runs={names.map(agent => ({agent, status: 'Processing'}))}/></div>
}

export function MunshiMark({ size }: { size: number }) {
  const { voice, jobs, result } = useWork()
  useEffect(() => {
    if (!result) return
    const timer = setTimeout(() => useWork.setState({result: ''}), 1800)
    return () => clearTimeout(timer)
  }, [result])
  return <Mark size={size} phase={voice || (Object.keys(jobs).length ? 'thinking' : result || 'idle')}/>
}
