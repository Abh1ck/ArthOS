import { specialists } from '../specialists'
import { useState, useEffect, useRef } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { AnimatePresence, motion } from 'motion/react'
import { Maximize2, Minus, Mic, Send, Volume2, Plus, X, History } from 'lucide-react'
import { thread, chooseThread, command } from '../services/munshi'
import { Mark } from './Marks'
import { t, locales, useLocale, languages } from '../i18n'
import { chat, useApi, type Page } from '../services/api'
import { type Owner, details, saveProfile, problem } from '../services/owner'
import { Payment } from './Payment'
import type { Browser, Recognition } from '../pages/VoicePage'
import { Button } from './ui'

type Conversation = { id: string; title: string; messages: { role: string; content: string }[] }
export function Floating({ owner, profile }: { owner: Owner; profile: () => void }) {
  const navigate = useNavigate()
  const { language } = useLocale(),
    page = useLocation().pathname.slice(1)
  const [muted, mute] = useState(false)
  const [welcome, greet] = useState(!sessionStorage.getItem('welcome'))
  const [open, toggle] = useState(false),
    [input, set] = useState(''),
    [state, status] = useState('Ready')
  const [error, fail] = useState(''),
    [history, browse] = useState(false),
    [payment, pay] = useState(false)
  const [search, filter] = useState('')
  const [mode, source] = useState(''),
    [proposal, propose] = useState<typeof language>()
  const id = thread((s) => s.id)
  const q = useApi<Page<Conversation>>('/conversations?page_size=100')
  const messages = q.data?.items.find((x) => x.id === id)?.messages || []
  const answer = messages.filter((x) => x.role === 'assistant').at(-1)?.content
  const mic = useRef<Recognition | null>(null),
    end = useRef<HTMLDivElement>(null)
  const browser = window as Browser,
    Engine = browser.SpeechRecognition || browser.webkitSpeechRecognition
  useEffect(() => {
    sessionStorage.setItem('welcome', '1')
    const timer = setTimeout(() => greet(false), 6500)
    return () => {
      clearTimeout(timer)
      mic.current?.abort()
      window.speechSynthesis?.cancel()
      chooseThread()
    }
  }, [])
  useEffect(() => {
    end.current?.scrollIntoView?.({ block: 'nearest' })
  }, [messages.length, open])
  useEffect(() => {
    function start(e: Event) {
      const { query, search } = (e as CustomEvent).detail
      set(query)
      filter(search)
      pay(true)
      toggle(true)
      greet(false)
      browse(false)
      fail('')
    }
    function preference(e: Event) {
      toggle(true)
      greet(false)
      pay(false)
      browse(false)
      void submit((e as CustomEvent<string>).detail)
    }
    window.addEventListener('payment', start)
    window.addEventListener('preference', preference)
    return () => {
      window.removeEventListener('payment', start)
      window.removeEventListener('preference', preference)
    }
  })
  function hide() {
    greet(false)
    toggle(false)
    window.speechSynthesis?.cancel()
    mic.current?.abort()
  }
  function reset() {
    chooseThread()
    set('')
    pay(false)
    browse(false)
    fail('')
    source('')
    propose(undefined)
    status('Ready')
  }
  function listen() {
    if (!Engine) return
    if (state === 'Listening') {
      mic.current?.stop()
      return
    }
    window.speechSynthesis?.cancel()
    fail('')
    try {
      const r = new Engine()
      mic.current = r
      r.lang = locales[language]
      r.onresult = (e) => {
        set(e.results[0][0].transcript)
        fail(t('Review the transcript before submitting'))
      }
      r.onerror = () => {
        status('Error')
        fail(t('Speech unavailable · type instead'))
      }
      r.onend = () => status((s) => (s === 'Listening' ? 'Ready' : s))
      r.start()
      status('Listening')
    } catch {
      status('Error')
      fail(t('Speech unavailable · type instead'))
    }
  }
  function speak(text: string) {
    if (!window.speechSynthesis) return
    window.speechSynthesis.cancel()
    if (state === 'Speaking') {
      status('Ready')
      return
    }
    const u = new SpeechSynthesisUtterance(text)
    u.lang = locales[language]
    u.onend = () => status('Ready')
    u.onerror = () => status('Error')
    status('Speaking')
    window.speechSynthesis.speak(u)
  }
  async function submit(text: string) {
    if (!text.trim() || state === 'Processing' || state === 'Listening') return
    fail('')
    propose(undefined)
    browse(false)
    if (/profile|प्रोफ़ाइल|ಪ್ರೊಫೈಲ್/i.test(text)) {
      hide()
      profile()
      return
    }
    const lang = languages.find((_, i) =>
      new RegExp([/english|अंग्रेज़ी|ಇಂಗ್ಲಿಷ್/i, /hindi|हिंदी|ಹಿಂದಿ/i, /kannada|कन्नड़|ಕನ್ನಡ/i][i]).test(
        text,
      ),
    )
    if (lang && /language|change|switch|भाषा|ಭಾಷೆ|badlo/i.test(text)) {
      propose(lang)
      return
    }
    if (/change language|switch language|bhasha|भाषा|ಭಾಷೆ/i.test(text)) {
      hide()
      profile()
      return
    }
    if (/draft reminder|schedule reminder|send reminder|अनुस्मारक|ಜ್ಞಾಪನೆ/i.test(text)) {
      hide()
      navigate('/recovery#reminders')
      return
    }
    if (command(text)) return
    status('Processing')
    try {
      const reply = await chat(text, language, id, undefined, undefined, page)
      set('')
      chooseThread(reply.conversation_id)
      source(reply.mode)
      status(reply.failed ? 'Error' : 'Saved')
      if (owner.voice && !muted && document.querySelector('.popup')) speak(reply.answer)
    } catch (e) {
      status('Error')
      fail(problem(e))
    }
  }
  const quick = specialists.find((a) => a[0] === page) || specialists[0]
  return (
    <div
      className="floating"
      onKeyDown={(e) => {
        if (e.key === 'Escape') hide()
      }}
    >
      <AnimatePresence>
        {welcome && !open && (
          <motion.button
            className="hello"
            exit={{ opacity: 0 }}
            onClick={() => {
              toggle(true)
              greet(false)
            }}
          >
            {t('Hello! What would you like to do for your business today?')}
          </motion.button>
        )}
        {open && (
          <motion.section
            key="chat"
            aria-label="Munshi"
            className="popup"
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 12 }}
            transition={{ duration: 0.18 }}
          >
            <header className="row between">
              <strong>Munshi</strong>
              <div className="row">
                <button
                  className="icon-button"
                  aria-label={t('History')}
                  onClick={() => {
                    browse(!history)
                    pay(false)
                  }}
                >
                  <History />
                </button>
                <button className="icon-button" aria-label={t('New conversation')} onClick={reset}>
                  <Plus />
                </button>
                <Link className="icon-button" aria-label={t('Expand')} to="/assistant" onClick={hide}>
                  <Maximize2 />
                </Link>
                <button className="icon-button" aria-label={t('Minimize')} onClick={hide}>
                  <Minus />
                </button>
                <button
                  className="icon-button"
                  aria-label={t('Close')}
                  onClick={() => {
                    hide()
                    reset()
                  }}
                >
                  <X />
                </button>
              </div>
            </header>
            <div className="scroll" aria-live="polite">
              {payment ? (
                <Payment
                  key={search}
                  initial={search}
                  query={input}
                  close={() => {
                    pay(false)
                    set('')
                  }}
                />
              ) : history ? (
                <div className="stack pad">
                  {q.data?.items.map((c) => (
                    <Button
                      key={c.id}
                      variant="secondary"
                      onClick={() => {
                        chooseThread(c.id)
                        browse(false)
                      }}
                    >
                      {c.title}
                    </Button>
                  ))}
                </div>
              ) : (
                <div className="stack pad">
                  {!messages.length && (
                    <>
                      <Mark />
                      <strong>{t('Hello! What would you like to do for your business today?')}</strong>
                      <Button variant="secondary" onClick={() => void submit(t(quick[2]))}>
                        {t(quick[2])}
                      </Button>
                    </>
                  )}
                  {messages.map((m, i) => (
                    <p key={i} className={m.role === 'user' ? 'mine' : ''}>
                      {m.content}
                    </p>
                  ))}
                  {proposal && (
                    <Button
                      onClick={() =>
                        void saveProfile({ ...details(owner), language: proposal })
                          .then(() => {
                            set('')
                            propose(undefined)
                            status('Saved')
                          })
                          .catch((e) => fail(problem(e)))
                      }
                    >
                      {t('Save changes')} · {proposal}
                    </Button>
                  )}
                  <div className="row">
                    <button
                      className="text-link"
                      onClick={() => {
                        filter('')
                        pay(true)
                      }}
                    >
                      {t('Record payment')}
                    </button>
                    <Link
                      to={'/' + (page === 'recovery' ? 'finance' : 'recovery')}
                      onClick={hide}
                      className="text-link"
                    >
                      {t(page === 'recovery' ? 'Finance Manager' : 'Payment Recovery')}
                    </Link>
                    <Link to="/settings" onClick={hide} className="text-link">
                      {t('Settings')}
                    </Link>
                  </div>
                  <div ref={end} />
                </div>
              )}
            </div>
            {error && <small role="alert">{error}</small>}
            {!payment && (
              <form
                onSubmit={(e) => {
                  e.preventDefault()
                  void submit(input)
                }}
              >
                <small role="status">
                  {t(state)} · {t(mode || 'Browser speech')}
                </small>
                <textarea
                  className="entry"
                  maxLength={2000}
                  aria-label={t('Message Munshi')}
                  placeholder={t('Message Munshi')}
                  value={input}
                  onChange={(e) => set(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
                      e.preventDefault()
                      void submit(input)
                    }
                  }}
                />
                <div className="row between">
                  <button
                    type="button"
                    className="icon-button"
                    disabled={!Engine}
                    onClick={listen}
                    aria-label={t('Request microphone access')}
                  >
                    <Mic />
                  </button>
                  <button
                    type="button"
                    className="icon-button"
                    disabled={muted || !answer || !window.speechSynthesis}
                    aria-label={t(state === 'Speaking' ? 'Stop playback' : 'Read aloud')}
                    onClick={() => answer && speak(answer)}
                  >
                    <Volume2 />
                  </button>
                  <button
                    type="button"
                    aria-pressed={muted}
                    onClick={() => {
                      mute(!muted)
                      window.speechSynthesis?.cancel()
                      status('Ready')
                    }}
                    disabled={state === 'Processing'}
                  >
                    {t(muted ? 'Unmute' : 'Mute')}
                  </button>
                  <Button
                    disabled={!input.trim() || state === 'Processing' || state === 'Listening'}
                    aria-label={t('Send message')}
                  >
                    <Send size={17} />
                  </Button>
                </div>
              </form>
            )}
          </motion.section>
        )}
      </AnimatePresence>
      <button
        className={'launcher ' + state}
        aria-label="Munshi"
        aria-expanded={open}
        onClick={() => {
          if (open) hide()
          else {
            greet(false)
            toggle(true)
          }
        }}
      >
        <Mark size={46} />
        <b>Munshi</b>
      </button>
    </div>
  )
}
