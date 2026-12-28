import { useTranscript } from '../components/useTranscript'
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { Mic, Pause } from 'lucide-react'
import { Button, Panel } from '../components/ui'
import { chat, type Reply } from '../services/api'
import type { Language } from '../types'
import { PageHeader } from './shared'

import { chooseThread, thread, command, detect } from '../services/munshi'
import { t, useLocale } from '../i18n'
import { useWork } from '../services/work'
import { stopVoice } from '../services/speech'
import { ExecutionLine, Working, MunshiMark } from '../components/Team'
import { ReplyDetails } from '../components/ReplyDetails'
import type { ReplyLanguage } from '../services/sarvam'
import { VoiceControls } from '../components/VoiceControls'
import { speech, type Recognition } from '../services/speech'
const codes = { English: 'en-IN', Hindi: 'hi-IN', Kannada: 'kn-IN' }
export function VoicePage() {
  const [advanced, setAdvanced] = useState(typeof AudioWorkletNode !== 'undefined')
  const [spokenLanguage, setSpokenLanguage] = useState<ReplyLanguage>()
  const Engine = speech.recognition()
  const mic = useRef<Recognition | null>(null)
  const [language, setLanguage] = useState<ReplyLanguage | 'Auto'>('Auto')
  const preferred = useLocale((s) => s.language)
  const conversation = thread((s) => s.id)
  const [text, setText] = useState('')
  const [answer, setAnswer] = useState<Reply>()
  const [speaking, setSpeaking] = useState(false)
  const [recording, record] = useState(false)
  const [error, fail] = useState('')
  const [busy, wait] = useState(false)
  const transcript = useTranscript(text, recording)
  useEffect(
    () => () => {
      mic.current?.abort()
      stopVoice()
    },
    [],
  )
  useEffect(() => {
    if (advanced || (!recording && !speaking)) return
    useWork.setState({ voice: recording ? 'listening' : 'speaking' })
    return () => { useWork.setState({ voice: '' }) }
  }, [advanced, recording, speaking])

  function listen() {
    if (!Engine) return
    if (recording) {
      mic.current?.stop()
      return
    }
    fail('')
    try {
      stopVoice()
      const recognition = new Engine()
      mic.current = recognition
      recognition.interimResults = true
      recognition.lang = codes[language === 'Auto' ? preferred : language === 'Hinglish' ? 'Hindi' : language]
      recognition.onresult = (e) => {
        const result = e.results[0][0]
        setText(Array.from(e.results, (row) => row[0].transcript).join(' '))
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
    if (busy || recording) return
    stopVoice()
    wait(true)
    fail('')
    try {
      if (command(text)) return
      const detected = spokenLanguage ?? detect(text, preferred)
      const reply = await chat(text, language === 'Auto' ? (advanced ? undefined : detected) : language,
        conversation, undefined, undefined, undefined, spokenLanguage, 'voice')
      chooseThread(reply.conversation_id)
      setAnswer(reply)
      setSpokenLanguage(undefined)
    } catch (e) {
      fail((e as Error).message)
    } finally {
      wait(false)
    }
  }
  function speak() {
    if (!answer) return
    const utterance = speech.utterance(answer.answer)
    utterance.lang = codes[answer.language === 'Hinglish' ? 'Hindi' : answer.language]
    utterance.onstart = () => setSpeaking(true)
    utterance.onend = () => setSpeaking(false)
    utterance.onerror = (e) => {
      setSpeaking(false)
      if (!['interrupted', 'canceled'].includes(e.error)) fail(t('Playback unsupported'))
    }
    stopVoice()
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
            <MunshiMark size={56}/>
            <Working surface="voice" />
            <label className="field-label">
              {t('Conversation language')}
              <select
                disabled={recording || busy}
                value={language}
                onChange={(e) => setLanguage(e.target.value as Language)}
              >
                <option value="Auto">{t('Auto detect')}</option>
                <option value="Hinglish">{t('Hinglish')}</option>
                {Object.keys(codes).map((k) => (
                  <option key={k} value={k}>
                    {t(k)}
                  </option>
                ))}
              </select>
            </label>
            <Button variant="secondary" disabled={busy || recording} onClick={() => {
              stopVoice()
              setSpeaking(false)
              setAdvanced(!advanced)
              setSpokenLanguage(undefined)
              fail('')
            }}>{t(advanced ? 'Browser speech' : 'Sarvam voice controls')}</Button>
            {advanced ? (
              <VoiceControls language={preferred} recognition={language} autoId={answer?.message_id} draft={text}
                answer={answer?.message_id ? { id: answer.message_id, content: answer.answer, language: answer.language } : undefined}
                disabled={busy} onBusy={record}
                onText={(value, lang) => { setText(value); setSpokenLanguage(lang) }} />
            ) : <div className="voice-control-main">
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
            </div>}
            {error && <p role="alert">{error}</p>}
          </div>
        </Panel>
        <Panel title="Editable transcript">
          <div className="voice-transcript">
            <label className="field-label">
              {t('Question')}
              <textarea ref={transcript} disabled={advanced && recording} rows={5} maxLength={2000} value={text} onChange={(e) => { setSpokenLanguage(undefined); setText(e.target.value) }} />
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
            <ExecutionLine runs={answer?.executions}/>
            <ReplyDetails rows={answer?.details} />
          </div>
        </Panel>
        <Panel title="Spoken response">
          <div className="voice-playback">
            {advanced ? t('Use voice controls above for playback.') : speech.playback() ? (
              <>
                {speaking && <span role="status">{t('Speaking')}</span>}
                <Button disabled={!answer} onClick={speak}>
                  {t('Read aloud')}
                </Button>
                <Button variant="secondary" onClick={() => { setSpeaking(false); speech.playback()?.cancel() }}>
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
