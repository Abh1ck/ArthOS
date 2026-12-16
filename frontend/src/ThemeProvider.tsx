import { useEffect, useLayoutEffect, useState, type ReactNode } from 'react'
import { ThemeContext, type Theme } from './theme'
export function ThemeProvider({ children }: { children: ReactNode }) {
  const [preference, choose] = useState<Theme | 'system'>(() => {
    const p = localStorage.getItem('arthos-theme')
    return p === 'light' || p === 'dark' ? p : 'system'
  })
  const [dark, setDark] = useState(() => window.matchMedia?.('(prefers-color-scheme: dark)').matches)
  useEffect(() => {
    const mq = window.matchMedia?.('(prefers-color-scheme: dark)')
    const update = () => setDark(mq?.matches)
    mq?.addEventListener?.('change', update)
    return () => mq?.removeEventListener?.('change', update)
  }, [])
  const theme = preference === 'system' ? (dark ? 'dark' : 'light') : preference
  useLayoutEffect(() => {
    document.documentElement.dataset.theme = theme
  }, [theme])
  return (
    <ThemeContext.Provider
      value={{
        theme,
        preference,
        setTheme: (p) => {
          localStorage.setItem('arthos-theme', p)
          choose(p)
        },
      }}
    >
      {children}
    </ThemeContext.Provider>
  )
}
