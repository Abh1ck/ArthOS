import { prefer, t, useLocale } from './i18n'
import type { Language } from './types'
export function Languages({ onChange = prefer }: { onChange?: (value: Language) => void }) {
  const { language } = useLocale()
  return (
    <select
      className="select-compact"
      aria-label={t('Language')}
      value={language}
      onChange={(e) => onChange(e.target.value as Language)}
    >
      <option value="English">English</option>
      <option value="Hindi">हिन्दी</option>
      <option value="Kannada">ಕನ್ನಡ</option>
    </select>
  )
}
