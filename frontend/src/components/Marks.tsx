import { specialists } from '../specialists'
const emblems = [
  <g key="finance"><path d="M11 14 Q22 11 30 19V54Q22 47 11 48Z" opacity=".64"/><path d="M34 19Q42 11 53 14V48Q43 47 34 54Z"/><path className="detail" d="M16 26L24 29M16 35L24 38M40 30L48 26M40 39L48 35" stroke="currentColor" strokeWidth="4"/></g>,
  <g key="recovery"><circle cx="32" cy="32" r="12" opacity=".78"/><path d="M32 25L37 32L32 39L27 32Z" fill="currentColor"/><path className="detail" d="M13 23A21 21 0 1 1 12 39M9 12L10 27L24 23" fill="none" stroke="white" strokeWidth="6"/></g>,
  <g key="reconciliation" fill="none" stroke="white" strokeWidth="7"><path d="M23 42H20A11 11 0 0 1 20 20H41L34 13" opacity=".64"/><path className="detail" d="M41 22H44A11 11 0 0 1 44 44H23L30 51"/><path d="M26 32H38" strokeWidth="4"/></g>,
  <g key="security"><path d="M32 7L54 16V29Q54 46 32 57Q10 46 10 29V16Z" opacity=".5"/><path d="M32 13L16 20V29Q16 42 32 50Z"/><path className="detail" d="M21 30L29 38L44 23" fill="none" stroke="currentColor" strokeWidth="6"/><path d="M32 35L44 23" stroke="white" strokeWidth="6"/></g>,
  <g key="growth"><path d="M11 51V35L19 39V51ZM24 51V32L32 28V51ZM37 51V36L45 32V51Z" opacity=".65"/><path className="detail" d="M10 13Q28 12 30 28Q13 31 10 13M31 25Q34 7 56 9Q56 31 35 31L47 16Z"/></g>,
  <g key="voice"><path d="M32 10C2 10 1 43 19 48L17 57L32 50C63 50 63 10 32 10Z" fillOpacity=".22" stroke="white" strokeWidth="3"/><path className="detail" d="M17 29V32M24 24V36M31 18V42M38 23V37M45 28V32" stroke="white" strokeWidth="4"/></g>,
]

export function Mark({ index = -1, size = 38, phase }: { index?: number; size?: number; phase?: string }) {
  const item = specialists[index]
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true"
      className={'insignia ' + (item?.[0] || 'munshi-mark') + ' ' + (phase || '')}
      style={{ flexShrink: 0, color: item?.[4] || '#123d32' }} fill="white" strokeLinecap="round" strokeLinejoin="round">
      {item ? <>
        <path fill="currentColor" d="M32 0C55 0 64 9 64 32S55 64 32 64 0 55 0 32 9 0 32 0"/>
        {emblems[index]}
      </> : <>
        <rect width="64" height="64" rx="23" fill="currentColor"/>
        <path fill="#a1f0bb" d="M10 45V18Q10 16 13 17L21 21 32 35 43 21 51 17Q54 16 54 18V45L45 50V32L32 48 19 32V50Z"/>
        <path fill="#5aced0" opacity=".55" d="M10 18L19 32V50L10 45Z"/>
        <circle className="spark" cx="32" cy="17" r="6" fill="#ffe5a3"/>
      </>}
    </svg>
  )
}
export function Brand() {
  return (
    <span className="wordmark">
      <Mark size={36} />
      ArthOS
    </span>
  )
}
