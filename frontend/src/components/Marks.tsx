import { specialists } from '../specialists'
export function Mark({ index = -1, size = 38 }: { index?: number; size?: number }) {
  const item = specialists[index]
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true" style={{ flexShrink: 0 }}>
      <rect width="64" height="64" rx={item ? 18 : 24} fill={item?.[4] || '#123d32'} />
      <path
        fillRule="evenodd"
        fill={item ? 'white' : '#a1f0bb'}
        d={item?.[5] || 'M10 46V18l11 5 11 13 11-13 11-5v28l-9 4V32L32 47 19 32v18z'}
      />
      {!item && <circle cx="32" cy="18" r="6" fill="#fff4c2" />}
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
