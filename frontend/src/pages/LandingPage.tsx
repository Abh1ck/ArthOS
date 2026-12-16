import { Languages } from '../Languages'
import { specialists } from '../specialists'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { AnimatePresence, motion, useReducedMotion } from 'motion/react'
import { ArrowRight, ArrowLeft, Volume2, Menu } from 'lucide-react'
import { Brand, Mark } from '../components/Marks'
import { ThemeToggle } from '../components/ThemeToggle'
import { t, useLocale, locales } from '../i18n'
import { money } from '../services/api'
import './welcome.css'

const reveal = { initial: { opacity: 0, y: 16 }, whileInView: { opacity: 1, y: 0 }, viewport: { once: true } }
function Example() {
  const [long, toggle] = useState(false)
  const values = long ? [36000, 24500, 48000] : [36000, 9500, 26000]
  return (
    <div className="sample stack">
      <div className="row between">
        <small>{t('Example shop · Illustration')}</small>
        <Mark />
      </div>
      <div className="row">
        {[false, true].map((v) => (
          <button key={String(v)} aria-pressed={v === long} onClick={() => toggle(v)}>
            {t(v ? 'Next 30 days' : 'Next 7 days')}
          </button>
        ))}
      </div>
      <div>
        <span>{t('Projected balance')}</span>
        <motion.strong key={String(long)} initial={{ opacity: 0.2 }} animate={{ opacity: 1 }}>
          {money((values[0] + values[1] - values[2]) * 100)}
        </motion.strong>
      </div>
      <svg viewBox="0 0 400 115" aria-hidden="true">
        <path d="M0 20H400M0 65H400M0 110H400" stroke="#ffffff33" strokeDasharray="4 4" />
        <motion.path
          animate={{
            d: long
              ? 'M0 45L60 28L120 70L170 54L240 61L310 32L395 95'
              : 'M0 45L60 38L120 65L170 83L240 62L310 90L395 80',
          }}
          fill="none"
          stroke="#a0f4b0"
          strokeWidth="4"
          strokeLinejoin="round"
        />
      </svg>
      {['Available cash', 'Expected receipts', 'Upcoming obligations'].map((k, i) => (
        <div key={k} className="row between">
          <span>{t(k)}</span>
          <b>{money(values[i] * 100)}</b>
        </div>
      ))}
    </div>
  )
}
export default function Welcome() {
  const [index, set] = useState(0),
    [open, menu] = useState(false),
    [playing, play] = useState(false)
  const { language } = useLocale(),
    reduced = useReducedMotion()
  const [, name, question, detail, color] = specialists[index]
  const change = (i: number) => {
    window.speechSynthesis?.cancel()
    play(false)
    set((i + 6) % 6)
  }
  useEffect(
    () => () => {
      window.speechSynthesis?.cancel()
    },
    [language],
  )
  const speech = () => {
    if (playing) {
      change(index)
      return
    }
    const u = new SpeechSynthesisUtterance(t(detail))
    u.lang = locales[language]
    u.onend = u.onerror = () => play(false)
    play(true)
    window.speechSynthesis.speak(u)
  }
  const story = t('Munshi brings your books into the conversation.')
  return (
    <div className="welcome">
      <header>
        <Link to="/">
          <Brand />
        </Link>
        <button
          className="icon-button nav-trigger"
          aria-label={t('Menu')}
          aria-expanded={open}
          onClick={() => menu(!open)}
        >
          <Menu />
        </button>
        <nav className={open ? 'shown' : ''}>
          {[
            ['how', 'How it works'],
            ['agents', 'Meet the team'],
            ['trust', 'Safety'],
            ['faq', 'Questions'],
          ].map(([id, key]) => (
            <a key={id} href={'#' + id} onClick={() => menu(false)}>
              {t(key)}
            </a>
          ))}
        </nav>
        <div className="row">
          <Languages />
          <ThemeToggle />
          <Link className="enter-link" to="/login">
            {t('Sign in')}
          </Link>
        </div>
      </header>
      <main>
        <section id="how">
          <motion.div {...(reduced ? {} : reveal)}>
            <h1>
              {t('Your business.')}
              <br />
              {t('Your intelligent Munshi.')}
            </h1>
            <p>{t('See what’s due, plan your cash and follow up on payments in your own language.')}</p>
            <div className="row">
              <Link className="button button-primary" to="/register">
                {t('Create account')} <ArrowRight size={18} />
              </Link>
              <Link className="button button-secondary" to="/login">
                {t('Sign in')}
              </Link>
            </div>
          </motion.div>
          <motion.div
            className="stage"
            initial={reduced ? false : { opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
          >
            <Example />
          </motion.div>
        </section>
        <section id="agents">
          <h2>
            {story.split(' ').map((w, i) => (
              <motion.span
                key={language + i}
                initial={{ opacity: reduced ? 1 : 0.38 }}
                whileInView={{ opacity: 1 }}
                viewport={{ once: true }}
                transition={{ delay: reduced ? 0 : i * 0.065 }}
              >
                {w}{' '}
              </motion.span>
            ))}
          </h2>
          <h3>{t('One question. Six specialists.')}</h3>
          <div
            className="row choices"
            role="group"
            aria-label={t('Meet the team')}
            onKeyDown={(e) => {
              if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
                const i = (index + (e.key === 'ArrowRight' ? 1 : 5)) % 6
                change(i)
                e.currentTarget.querySelectorAll('button')[i]?.focus()
              }
            }}
          >
            {specialists.map(([id, n], i) => (
              <button key={id} aria-pressed={index === i} aria-label={t(n)} onClick={() => change(i)}>
                <Mark index={i} />
              </button>
            ))}
          </div>
          <div
            className="showcase"
            aria-live="polite"
            onTouchStart={(e) => (e.currentTarget.dataset.x = String(e.touches[0].clientX))}
            onTouchEnd={(e) => {
              const dx = e.changedTouches[0].clientX - Number(e.currentTarget.dataset.x)
              if (Math.abs(dx) > 55) change(index + (dx < 0 ? 1 : -1))
            }}
          >
            <AnimatePresence mode="wait">
              <motion.div
                key={index}
                className="spotlight"
                initial={{ opacity: 0, x: 24 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -24 }}
                transition={{ duration: 0.19 }}
              >
                <div className="stack">
                  <Mark index={index} size={82} />
                  <h3>{t(name)}</h3>
                  <strong>{t(question)}</strong>
                  <p>{t(detail)}</p>
                </div>
                <div className="stack">
                  <small>{t('Example shop · Illustration')}</small>
                  {[
                    [
                      ['Available cash', 36],
                      ['Upcoming obligations', 26],
                    ],
                    [
                      ['Outstanding', 18],
                      ['Overdue', 9],
                    ],
                    [
                      ['Ledger', 16],
                      ['Settlement', 14],
                    ],
                    [
                      ['Claim', 20],
                      ['Ledger', 0],
                    ],
                    [
                      ['Revenue', 42],
                      ['Cost of goods', 28],
                    ],
                    [
                      ['Expected receipts', 19],
                      ['Upcoming obligations', 15],
                    ],
                  ][index].map(([k, v]) => (
                    <div className="stack" key={k}>
                      <div className="row between">
                        {t(String(k))}
                        <b>{money(Number(v) * 100000)}</b>
                      </div>
                      <motion.div
                        className="sample-bar"
                        style={{ background: color }}
                        initial={{ width: 0 }}
                        animate={{ width: Number(v) * 2 + '%' }}
                      />
                    </div>
                  ))}
                </div>
              </motion.div>
            </AnimatePresence>
            <div className="row">
              <button aria-label={t('Previous')} onClick={() => change(index - 1)}>
                <ArrowLeft />
              </button>
              {index + 1} / 6
              <button aria-label={t('Next')} onClick={() => change(index + 1)}>
                <ArrowRight />
              </button>
              {window.speechSynthesis && (
                <button onClick={speech}>
                  <Volume2 size={18} /> {t(playing ? 'Stop' : 'Listen')}
                </button>
              )}
            </div>
          </div>
        </section>
        <motion.section id="trust" {...(reduced ? {} : reveal)}>
          <h2>{t('Your decisions stay yours.')}</h2>
          <div id="faq">
            {[
              ['Does Munshi send money?', 'No. Review drafts yourself. Payments never move automatically.'],
              [
                'Is the demo my account?',
                'The demo uses synthetic records. Your new workspace starts empty.',
              ],
              ['Where does speech go?', 'Your browser may process speech remotely. Voice is optional.'],
            ].map(([q, a]) => (
              <details key={q}>
                <summary>{t(q)}</summary>
                <p>{t(a)}</p>
              </details>
            ))}
          </div>
        </motion.section>
      </main>
      <footer className="row between">
        <Brand />
        <span>© 2026 Index Zero</span>
        <Link to="/register">{t('Create account')} ↗</Link>
      </footer>
    </div>
  )
}
export { Welcome as LandingPage }
