import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { Mic, Pause } from 'lucide-react'
import { Button, Panel } from '../components/ui'
import { chat, type Reply } from '../services/api'
import type { Language } from '../types'
import { PageHeader } from './shared'

import { chooseThread, thread, command, detect } from '../services/munshi'
import { t, useLocale } from '../i18n'
import { speech, type Recognition } from '../services/speech'
const codes = { English: 'en-IN', Hindi: 'hi-IN', Kannada: 'kn-IN' }
export function VoicePage() {
  const Engine = speech.recognition()
  const mic = useRef<Recognition | null>(null)
  const [language, setLanguage] = useState<Language | 'Auto'>('Auto')
  const preferred = useLocale((s) => s.language)
  const conversation = thread((s) => s.id)
  const [text, setText] = useState('')
  const [answer, setAnswer] = useState<Reply>()
  const [recording, record] = useState(false)
  const [error, fail] = useState('')
  const [busy, wait] = useState(false)
  useEffect(
    () => () => {
      mic.current?.abort()
      speech.playback()?.cancel()
    },
    [],
  )
  function listen() {
    if (!Engine) return
    if (recording) {
      mic.current?.stop()
      return
    }
    fail('')
    try {
      speech.playback()?.cancel()
      const recognition = new Engine()
      mic.current = recognition
      recognition.lang = codes[language === 'Auto' ? preferred : language]
      recognition.onresult = (e) => {
        const result = e.results[0][0]
        setText(result.transcript)
        if ((result.confidence ?? 1) < 0.65) fail(t('Review the transcript before submitting'))
      }
      recognition.onend = () => record(false)
      recognition.onerror = (e) => {
        record(false)
        fail(
          e.error === 'not-allowed'
            ? t('Microphone permission was denied.')
            : t('Speech unavailable · type instead'),
        )
      }
      record(true)
      recognition.start()
    } catch {
      record(false)
      fail(t('Speech unavailable · type instead'))
    }
  }
  async function submit() {
    wait(true)
    fail('')
    try {
      if (command(text)) return
      const detected = detect(text, preferred)
      const reply = await chat(text, language === 'Auto' ? detected : language, conversation)
      chooseThread(reply.conversation_id)
      setAnswer(reply)
    } catch (e) {
      fail((e as Error).message)
    } finally {
      wait(false)
    }
  }
  function speak() {
    if (!answer) return
    const utterance = speech.utterance(answer.answer)
    utterance.lang = codes[answer.language]
    utterance.onerror = (e) => {
      if (!['interrupted', 'canceled'].includes(e.error)) fail(t('Playback unsupported'))
    }
    speech.playback()?.cancel()
    speech.playback()?.speak(utterance)
  }
  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="MULTILINGUAL VOICE ASSISTANT"
        title="Talk through the numbers."
        subtitle="Your browser may process speech remotely. Use synthetic information only. Language availability varies."
      />
      <div className="voice-layout">
        <Panel title="Voice controls">
          <div className="voice-controls">
            <label className="field-label">
              {t('Conversation language')}
              <select
                disabled={recording || busy}
                value={language}
                onChange={(e) => setLanguage(e.target.value as Language)}
              >
                <option value="Auto">{t('Auto detect')}</option>
                {Object.keys(codes).map((k) => (
                  <option key={k} value={k}>
                    {t(k)}
                  </option>
                ))}
              </select>
            </label>
            <div className="voice-control-main">
              <button
                className={'voice-mic ' + (recording ? 'recording' : '')}
                disabled={!Engine || busy}
                aria-label={recording ? t('Stop recording') : t('Request microphone access')}
                onClick={listen}
              >
                {recording ? <Pause /> : <Mic />}
              </button>
              <strong>
                {!Engine
                  ? t('Speech unavailable · type instead')
                  : recording
                    ? t('Listening · tap to stop')
                    : t('Tap to start recognition')}
              </strong>
            </div>
            {error && <p role="alert">{error}</p>}
          </div>
        </Panel>
        <Panel title="Editable transcript">
          <div className="voice-transcript">
            <label className="field-label">
              {t('Question')}
              <textarea rows={5} maxLength={2000} value={text} onChange={(e) => setText(e.target.value)} />
            </label>
            <Button disabled={!text.trim() || busy || recording} onClick={() => void submit()}>
              {busy ? t('Processing') : t('Ask Munshi')}
            </Button>
          </div>
        </Panel>
      </div>
      <div className="voice-layout voice-detail-grid">
        <Panel title="Agent response">
          <div className="voice-response">
            <strong>{answer && t(answer.mode)}</strong>
            <p>{answer?.answer || t('Ask a question to see the analysis.')}</p>
          </div>
        </Panel>
        <Panel title="Spoken response">
          <div className="voice-playback">
            {speech.playback() ? (
              <>
                <Button disabled={!answer} onClick={speak}>
                  {t('Read aloud')}
                </Button>
                <Button variant="secondary" onClick={() => speech.playback()?.cancel()}>
                  {t('Stop playback')}
                </Button>
              </>
            ) : (
              t('Playback unsupported')
            )}
            <Link className="text-link" to="/assistant">
              {t('Open conversation history')}
            </Link>
          </div>
        </Panel>
      </div>
    </div>
  )
}
