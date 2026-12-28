import { useEffect, useRef, useState } from 'react'
import { Mic, Pause, Play, SlidersHorizontal, Square, Volume2, X } from 'lucide-react'
import { detect } from '../services/munshi'
import { streamSpeech } from '../services/liveSpeech'
import { locales, t } from '../i18n'
import type { Language } from '../types'
import { useApi } from '../services/api'
import { speech, claimVoice } from '../services/speech'
import { useWork } from '../services/work'
import { envelope, meterPlayback } from '../services/wave'
import { capture, voiceRequest, type ReplyLanguage, type InputLanguage, type SpeechConfig, type SpeechMessage } from '../services/sarvam'

type Props = {
  answer?: SpeechMessage
  draft?: string
  autoId?: string
  recognition?: InputLanguage
  onLanguage?: (value: InputLanguage) => void
  language: Language
  disabled: boolean
  muted?: boolean
  onText: (text: string, language?: ReplyLanguage) => void
  onBusy: (value: boolean) => void
}

type Phase = 'Ready' | 'Connecting…' | 'Listening' | 'Transcribing' | 'Preparing audio' | 'Speaking' | 'Paused'

export function VoiceControls({ answer, draft = '', autoId, recognition, onLanguage, language, onText, onBusy, disabled, muted }: Props) {
  const config = useApi<SpeechConfig>('/speech')
  const [browser, setBrowser] = useState(() => sessionStorage.getItem('voice-browser') === 'yes')
  const [options, expand] = useState(false)
  const [choice, setInput] = useState<InputLanguage>('Auto')
  const input = recognition ?? choice
  const [automatic, setAutomatic] = useState(false)
  const [identified, identify] = useState('')
  const [batch, setBatch] = useState(false)
  const original = useRef('')
  const played = useRef<string | undefined>(undefined)
  const [phase, setPhase] = useState<Phase>('Ready')
  const [hint, setHint] = useState('')
  const [voices, setVoices] = useState<Record<string, string>>(() => Object.fromEntries(
    [...Object.keys(locales), 'Hinglish'].map((name) => [name, sessionStorage.getItem('speaker-' + name) || '']),
  ))
  const job = useRef<AbortController | null>(null)
  const finish = useRef<() => void>(undefined)
  const audio = useRef<HTMLAudioElement | null>(null)
  const cached = useRef<{ key: string; blob: Blob } | null>(null)
  const lang = answer?.language || language
  const speakers = config.data?.voices?.[lang] || []
  const speaker = speakers.includes(voices[lang]) ? voices[lang] : speakers[0]
  const remote = !!config.data?.configured && !browser
  const recording = phase === 'Listening'
  const waiting = ['Connecting…', 'Transcribing', 'Preparing audio'].includes(phase)
  const playing = phase === 'Speaking' || phase === 'Paused'

  const [levels, setLevels] = useState<number[]>([])
  useEffect(() => {
    if (phase === 'Ready') return
    const voice = recording ? 'listening' : phase === 'Speaking' ? 'speaking' : waiting ? 'thinking' : 'idle'
    useWork.setState({voice})
    return () => { useWork.setState({voice: ''}) }
  }, [phase, recording, waiting])

  function stop() {
    job.current?.abort()
    job.current = null
    finish.current = undefined
    audio.current = null
    setPhase('Ready')
    onBusy(false)
  }
  useEffect(() => () => {
    job.current?.abort()
    job.current = null
    cached.current = null
    onBusy(false)
  }, [onBusy, answer?.id, muted])

  function begin() {
    const controller = new AbortController()
    claimVoice(stop, controller.signal)
    job.current = controller
    controller.signal.addEventListener('abort', () => {
      setPhase('Ready')
      setLevels([])
    })
    setHint('')
    return controller.signal
  }
  function fail(signal: AbortSignal, error: unknown) {
    if (signal.aborted) return
    stop()
    useWork.setState({result: 'error'})
    const denied = error instanceof Error && error.name === 'NotAllowedError'
    const reason = error instanceof Error && error.name === 'TimeoutError' ? 'Speech request timed out'
      : error instanceof Error && error.name === 'Error' ? error.message : 'Speech unavailable'
    setHint(t(denied ? 'Microphone permission was denied.' : reason))
    if (remote && !denied) {
      setBrowser(true)
      expand(true)
    }
  }
  async function transcribe(signal: AbortSignal, data: Blob) {
    setPhase('Transcribing')
    try {
      const res = await voiceRequest('transcribe?consent=true&language=' + input, signal, data)
      const result = await res.json()
      if (signal.aborted) return
      onText(result.transcript, input === 'Auto' ? result.language : input)
      identify(result.language)
      stop()
      setHint(t('Review the transcript before submitting'))
    } catch (error) { fail(signal, error) }
  }
  async function listen() {
    if (recording) {
      const finishNow = finish.current
      finish.current = undefined
      return finishNow?.()
    }
    if (playing) stop()
    original.current = draft
    setBatch(false)
    identify('')
    if (!remote && speech.recognition() && !window.confirm(t('Your browser may process speech remotely. Use synthetic information only. Language availability varies.'))) return
    if (remote && !window.confirm(t('Send up to 30 seconds of audio to Sarvam? Use synthetic information only.'))) return
    const signal = begin()
    onBusy(true)
    setPhase('Connecting…')
    try {
      if (remote) {
        const live = streamSpeech(signal, input, (text, detected) => {
          onText(text, detected)
          identify(input === 'Auto' ? detect(text, language) : input)
        }, () => setBatch(true))
        if (!live) setBatch(true)
        const complete = await capture(signal, async (data) => {
          if (signal.aborted) return
          setPhase('Transcribing')
          const received = await live?.finish()
          if (signal.aborted) return
          if (!received) return transcribe(signal, data)
          stop()
          setHint(t('Review the transcript before submitting'))
        }, pcm => {
          if (signal.aborted) return
          setLevels(envelope(pcm))
          live?.send(pcm)
        })
        if (signal.aborted) return
        finish.current = complete
      } else {
        const Engine = speech.recognition()
        if (!Engine) throw Error('Speech unavailable · type instead')
        const recognizer = new Engine()
        recognizer.lang = locales[input === 'Auto' ? language : input === 'Hinglish' ? 'Hindi' : input]
        recognizer.interimResults = true
        recognizer.continuous = true
        recognizer.onresult = (e) => {
          if (signal.aborted) return
          const text = Array.from(e.results, (result) => result[0].transcript).join(' ')
          onText(text.slice(0, 2000), input === 'Auto' ? undefined : input)
          setHint(t('Review the transcript before submitting'))
        }
        recognizer.onerror = (e) => fail(signal, Error(e.error === 'not-allowed'
          ? 'Microphone permission was denied.' : 'Speech unavailable · type instead'))
        recognizer.onend = () => { if (!signal.aborted) stop() }
        signal.addEventListener('abort', () => recognizer.abort())
        finish.current = () => recognizer.stop()
        recognizer.start()
        const deadline = window.setTimeout(() => recognizer.stop(), 30000)
        signal.addEventListener('abort', () => window.clearTimeout(deadline))
      }
      if (!signal.aborted) setPhase('Listening')
    } catch (error) { fail(signal, error) }
  }

  async function play(auto = false) {
    if (!answer || muted) return
    const key = answer.id + speaker
    if (!auto && remote && cached.current?.key !== key &&
        !window.confirm(t('Send this response to Sarvam for playback? Use synthetic information only.'))) return
    const signal = begin()
    try {
      if (!remote) {
        const engine = speech.playback()
        if (!engine) throw Error('Playback unsupported')
        const utterance = speech.utterance(answer.content)
        utterance.lang = locales[lang === 'Hinglish' ? 'Hindi' : lang]
        utterance.onend = () => { if (!signal.aborted) stop() }
        utterance.onerror = () => fail(signal, Error('Playback unsupported'))
        signal.addEventListener('abort', () => engine.cancel())
        setPhase('Speaking')
        engine.speak(utterance)
        return
      }
      setPhase('Preparing audio')
      if (cached.current?.key !== key) {
        const response = await voiceRequest('speak/' + answer.id + '?consent=true&speaker=' + encodeURIComponent(speaker), signal)
        const blob = await response.blob()
        if (signal.aborted) return
        cached.current = { key, blob }
      }
      const url = URL.createObjectURL(cached.current.blob)
      const player = new Audio(url)
      audio.current = player
      void meterPlayback(cached.current.blob, player, signal, setLevels)
      signal.addEventListener('abort', () => {
        player.pause()
        URL.revokeObjectURL(url)
      })
      player.onended = () => { if (!signal.aborted) stop() }
      player.onerror = () => fail(signal, Error('Playback unsupported'))
      await player.play()
      if (!signal.aborted) setPhase('Speaking')
    } catch (error) {
      if (signal.aborted) return
      if (error instanceof Error && error.name === 'NotAllowedError') {
        stop()
        setHint(t('Press play to start audio'))
      } else fail(signal, error)
    }
  }
  async function pause() {
    const signal = job.current?.signal
    if (!signal) return
    try {
      if (phase === 'Speaking') {
        if (audio.current) audio.current.pause()
        else speech.playback()?.pause()
        setPhase('Paused')
      } else {
        if (audio.current) await audio.current.play()
        else speech.playback()?.resume()
        if (!signal.aborted) setPhase('Speaking')
      }
    } catch (error) { fail(signal, error) }
  }
  useEffect(() => {
    if (!automatic || muted || disabled || !autoId || autoId !== answer?.id || played.current === autoId) return
    played.current = autoId
    void play(true)
  })

  function cancel() {
    if (recording || phase === 'Connecting…' || phase === 'Transcribing') {
      onText(original.current)
      identify('')
    }
    stop()
  }

  const displayLanguage = input !== 'Auto' ? input : draft.trim() ? detect(draft, language) : answer?.language || identified
  const label = recording ? 'Stop recording' : 'Request microphone access'
  const action = phase === 'Speaking' ? 'Pause' : phase === 'Paused' ? 'Resume' : 'Read aloud'
  return (
    <div className="munshi-voice" data-phase={phase}>
      <button type="button" className="icon-button" data-listening={recording}
        aria-label={t(label)} title={t(label)} disabled={disabled || waiting} onClick={listen}>
        {recording ? <Square /> : <Mic />}
      </button>
      <button type="button" className="icon-button" aria-label={t(action)} title={t(action)}
        disabled={muted || !answer || waiting || recording} onClick={playing ? pause : () => play()}>
        {phase === 'Speaking' ? <Pause /> : phase === 'Paused' ? <Play /> : <Volume2 />}
      </button>
      {phase !== 'Ready' && <button type="button" className="icon-button"
        aria-label={t(playing ? 'Stop playback' : 'Cancel')} onClick={cancel}><X /></button>}
      <button type="button" className="voice-options" disabled={phase !== 'Ready'}
        aria-label={t('Voice settings')} aria-expanded={options} onClick={() => expand(!options)}>
        <SlidersHorizontal size={15} /> {remote ? 'Sarvam' : t('Browser speech')}
      </button>
      {options && <div className="voice-choices">
        <label className="voice-auto"><input type="checkbox" checked={automatic} disabled={muted}
          onChange={(e) => {
            if (e.target.checked && !window.confirm(t('Speak new replies automatically? Replies may be sent to Sarvam. Use synthetic information only.'))) return
            played.current = autoId
            setAutomatic(e.target.checked)
            if (!e.target.checked) stop()
          }} />{t('Voice conversation')}</label>
        <select aria-label={t('Speech provider')} value={remote ? 'Sarvam' : 'Browser'}
          disabled={phase !== 'Ready'} onChange={(e) => {
            const local = e.target.value === 'Browser'
            sessionStorage.setItem('voice-browser', local ? 'yes' : 'no')
            setBrowser(local)
            setHint('')
          }}>
          {config.data?.configured && <option>Sarvam</option>}
          <option value="Browser">{t('Browser speech')}</option>
        </select>
        {!recognition && <select aria-label={t('Conversation language')} value={input} disabled={phase !== 'Ready'}
          onChange={(e) => {
            setInput(e.target.value as InputLanguage)
            onLanguage?.(e.target.value as InputLanguage)
          }}>
          {['Auto','English','Hindi','Kannada','Hinglish'].map((name) =>
            <option key={name} value={name}>{t(name)}</option>)}
        </select>}
        {remote && <select aria-label={t('Voice')} value={speaker} disabled={phase !== 'Ready'}
          onChange={(e) => {
            sessionStorage.setItem('speaker-' + lang, e.target.value)
            setVoices({ ...voices, [lang]: e.target.value })
          }}>
          {speakers.map((id) => <option key={id} value={id}>{id.split('_')[0]} · {t(lang)}</option>)}
        </select>}
      </div>}
      {(hint || phase !== 'Ready' || disabled || displayLanguage) && <small role="status">
        {(recording || phase === 'Speaking') && levels.length > 0 &&
          <span className="voice-wave" aria-hidden="true">
            {levels.map((level, i) => <i key={i} style={{transform: 'scaleY(' + (.1 + level * .9) + ')'}}/>)}
          </span>}
        {displayLanguage && t(displayLanguage)}
        {displayLanguage && (phase !== 'Ready' || hint || disabled) && ' · '}
        {recording && batch && t('Transcript after stop') + ' · '}
        {disabled ? t('Processing') :
          phase === 'Ready' ? <span>{hint}</span> : t(recording ? 'Listening · tap to stop' : phase)}
      </small>}
    </div>
  )
}
