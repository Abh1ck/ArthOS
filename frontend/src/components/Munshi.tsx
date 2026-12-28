import { useTranscript } from './useTranscript'
import { specialists } from '../specialists'
import { useState, useEffect, useRef } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { AnimatePresence, motion } from 'motion/react'
import { Maximize2, Minus, Send, Plus, X, History } from 'lucide-react'
import { thread, chooseThread, command } from '../services/munshi'
import { ExecutionLine, Working, MunshiMark } from './Team'
import { t, useLocale, languages } from '../i18n'
import { chat, useApi, type Page } from '../services/api'
import { type Owner, details, saveProfile, problem } from '../services/owner'
import { Payment } from './Payment'
import { stopVoice } from '../services/speech'
import { ReplyDetails } from '../components/ReplyDetails'
import type { ReplyLanguage } from '../services/sarvam'
import { VoiceControls } from './VoiceControls'
import type { SpeechMessage } from '../services/sarvam'
import { Button } from './ui'

type Conversation = { id: string; title: string; messages: (SpeechMessage & { role: string })[] }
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
  const answer = messages.filter((x) => x.role === 'assistant').at(-1)
  const launcher = useRef<HTMLButtonElement>(null)
  const popup = useRef<HTMLElement>(null)
  useEffect(() => {
    if (open) popup.current?.focus({ preventScroll: true })
  }, [open])
  const end = useRef<HTMLDivElement>(null)
  const [listening, setListening] = useState(false)
  const [detected, setDetected] = useState<ReplyLanguage>()
  const [override, setOverride] = useState<ReplyLanguage>()
  const [autoId, setAutoId] = useState<string>()
  const transcript = useTranscript(input, listening)
  useEffect(() => {
    sessionStorage.setItem('welcome', '1')
    const timer = setTimeout(() => greet(false), 6500)
    return () => {
      clearTimeout(timer)
      stopVoice()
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
    function reminder() {
      hide()
      navigate('/recovery#reminders')
      document.getElementById('reminders')?.focus()
    }
    function preference(e: Event) {
      toggle(true)
      greet(false)
      pay(false)
      browse(false)
      void submit((e as CustomEvent<string>).detail)
    }
    window.addEventListener('payment', start)
    window.addEventListener('reminder', reminder)
    window.addEventListener('preference', preference)
    return () => {
      window.removeEventListener('payment', start)
      window.removeEventListener('reminder', reminder)
      window.removeEventListener('preference', preference)
    }
  })
  function hide() {
    launcher.current?.focus({ preventScroll: true })
    greet(false)
    toggle(false)
    stopVoice()
  }
  function reset() {
    stopVoice()
    setDetected(undefined)
    chooseThread()
    set('')
    pay(false)
    browse(false)
    fail('')
    source('')
    propose(undefined)
    status('Ready')
  }
  const pending = useRef(false)
  async function submit(text: string) {
    if (!text.trim() || pending.current || state === 'Processing' || listening) return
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
    if (command(text)) return
    pending.current = true
    status('Processing')
    try {
      stopVoice()
      const reply = await chat(text, override, id, undefined, undefined, page, detected, 'floating')
      setAutoId(reply.message_id)
      set('')
      chooseThread(reply.conversation_id)
      source(reply.mode)
      status(reply.failed ? 'Error' : 'Saved')
      setDetected(undefined)
    } catch (e) {
      status('Error')
      fail(problem(e))
    } finally {
      pending.current = false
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
            ref={popup}
            id="floating-conversation"
            tabIndex={-1}
            onKeyDown={event => {
              if (event.key === 'Escape' && !event.defaultPrevented) hide()
            }}
            aria-label="Munshi"
            className="popup"
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 12 }}
            transition={{ duration: 0.18 }}
          >
            <header className="row between">
              <strong className="munshi-title"><MunshiMark size={30}/>Munshi</strong>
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
                        stopVoice()
                        setDetected(undefined)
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
                      <MunshiMark size={38}/>
                      <strong>{t('Hello! What would you like to do for your business today?')}</strong>
                      <Button variant="secondary" onClick={() => void submit(t(quick[2]))}>
                        {t(quick[2])}
                      </Button>
                    </>
                  )}
                  {messages.map((m, i) => (
                    <div key={i}><p className={m.role === 'user' ? 'mine' : ''}>
                      {m.content}
                    </p><ExecutionLine runs={m.executions}/><ReplyDetails rows={m.details} /></div>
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
                  <div className="row quick-links">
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
                  {t(state)} {mode && ' · ' + t(mode)}
                </small>
                <textarea ref={transcript}
                  className="entry"
                  maxLength={2000}
                  aria-label={t('Message Munshi')}
                  placeholder={t('Message Munshi')}
                  value={input}
                  disabled={listening}
                  onChange={(e) => { setDetected(undefined); set(e.target.value) }}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.repeat && !e.shiftKey && !e.nativeEvent.isComposing) {
                      e.preventDefault()
                      void submit(input)
                    }
                  }}
                />
                <Working surface="floating" />
                <VoiceControls draft={input} autoId={autoId} answer={answer}
                  onLanguage={(value) => setOverride(value === 'Auto' ? undefined : value)} language={language} muted={muted}
                  disabled={state === 'Processing'} onBusy={setListening}
                  onText={(text, lang) => { set(text); setDetected(lang) }} />
                <div className="row between">
                  <button
                    type="button"
                    className="button button-quiet"
                    aria-pressed={muted}
                    onClick={() => {
                      mute(!muted)
                      stopVoice()
                      status('Ready')
                    }}
                    disabled={state === 'Processing'}
                  >
                    {t(muted ? 'Unmute' : 'Mute')}
                  </button>
                  <Button
                    disabled={!input.trim() || state === 'Processing' || listening}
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
        ref={launcher}
        aria-controls={open ? 'floating-conversation' : undefined}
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
        <MunshiMark size={40} />
        <b>Munshi</b>
      </button>
    </div>
  )
}
