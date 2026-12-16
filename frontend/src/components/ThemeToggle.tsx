import { t } from '../i18n'
import { Moon, Sun } from 'lucide-react'
import { useTheme } from '../theme'

export function ThemeToggle() {
  const { theme, setTheme } = useTheme()
  const nextTheme = theme === 'dark' ? 'light' : 'dark'

  return (
    <button
      className="icon-button theme-toggle"
      type="button"
      aria-label={t(`Switch to ${nextTheme} mode`)}
      title={t(`Switch to ${nextTheme} mode`)}
      onClick={() => setTheme(nextTheme)}
    >
      {theme === 'dark' ? <Sun size={17} /> : <Moon size={17} />}
    </button>
  )
}
