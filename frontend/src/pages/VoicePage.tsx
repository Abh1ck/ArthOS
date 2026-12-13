import { useEffect, useRef, useState } from 'react'
import { AudioLines, Headphones, Mic, Pause } from 'lucide-react'
import { Button, EmptyState, Panel, Status } from '../components/ui'
import { useDemoStore } from '../store/useDemoStore'
import { formatINR, getFinancialSummary } from '../lib/finance'
import type { Language } from '../types'
import { PageHeader } from './shared'

type RecordingState = 'idle' | 'requesting' | 'recording' | 'ready' | 'unavailable' | 'permission-denied' | 'error'

function supportsLocalRecording() {
  return typeof navigator !== 'undefined'
    && Boolean(navigator.mediaDevices?.getUserMedia)
    && typeof MediaRecorder !== 'undefined'
}

export function VoicePage() {
  const [language, setLanguage] = useState<Language>('English')
  const [recordingState, setRecordingState] = useState<RecordingState>(() => supportsLocalRecording() ? 'idle' : 'unavailable')
  const [recordingError, setRecordingError] = useState('')
  const [audioUrl, setAudioUrl] = useState('')
  const recorderRef = useRef<MediaRecorder | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const chunksRef = useRef<Blob[]>([])
  const failedRef = useRef(false)
  const summary = getFinancialSummary(useDemoStore((state) => state.data))

  useEffect(() => () => {
    if (recorderRef.current?.state === 'recording') recorderRef.current.stop()
    streamRef.current?.getTracks().forEach((track) => track.stop())
  }, [])

  useEffect(() => () => {
    if (audioUrl) URL.revokeObjectURL(audioUrl)
  }, [audioUrl])

  const startRecording = async () => {
    if (!supportsLocalRecording()) {
      setRecordingState('unavailable')
      return
    }

    setRecordingError('')
    setRecordingState('requesting')
    failedRef.current = false
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      streamRef.current = stream
      const recorder = new MediaRecorder(stream)
      recorderRef.current = recorder
      chunksRef.current = []
      recorder.addEventListener('dataavailable', (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data)
      })
      recorder.addEventListener('error', () => {
        failedRef.current = true
        setRecordingError('The browser could not record audio locally. No audio was uploaded.')
        setRecordingState('error')
        if (recorder.state === 'recording') recorder.stop()
      })
      recorder.addEventListener('stop', () => {
        stream.getTracks().forEach((track) => track.stop())
        streamRef.current = null
        recorderRef.current = null
        if (failedRef.current) return
        if (chunksRef.current.length === 0) {
          setRecordingError('No audio was captured. Check microphone access and try again.')
          setRecordingState('error')
          return
        }
        const recording = new Blob(chunksRef.current, { type: recorder.mimeType || 'audio/webm' })
        setAudioUrl(URL.createObjectURL(recording))
        setRecordingState('ready')
      })
      recorder.start()
      setRecordingState('recording')
    } catch (error) {
      streamRef.current?.getTracks().forEach((track) => track.stop())
      streamRef.current = null
      recorderRef.current = null
      const permissionDenied = error instanceof DOMException && error.name === 'NotAllowedError'
      setRecordingState(permissionDenied ? 'permission-denied' : 'error')
      setRecordingError(permissionDenied
        ? 'Microphone access was denied. Allow access in your browser settings to record locally.'
        : 'Microphone access failed. Check that a microphone is available and try again.')
    }
  }

  const stopRecording = () => {
    if (recorderRef.current?.state === 'recording') recorderRef.current.stop()
  }

  const stateText: Record<RecordingState, string> = {
    idle: 'Microphone permission is requested only after you start.',
    requesting: 'Waiting for browser microphone permission…',
    recording: 'Recording locally in this browser. Nothing is uploaded.',
    ready: 'Local recording ready. Speech-to-text is unavailable.',
    unavailable: 'This browser does not support local microphone recording.',
    'permission-denied': 'Microphone permission was denied.',
    error: 'Local microphone recording failed.',
  }

  return <div className="page-stack">
    <PageHeader eyebrow="MULTILINGUAL VOICE ASSISTANT" title="Talk through the numbers." subtitle="A preview of a voice-first experience for busy moments in your day." />
    <div className="security-warning"><Headphones size={18} /><div><strong>Speech recognition and generated speech are unavailable.</strong><p>Microphone capture is local to this browser only. No audio is uploaded, transcribed or stored by ArthOS.</p></div></div>
    <div className="voice-layout">
      <Panel title="Voice controls">
        <div className="voice-controls">
          <label className="field-label">Conversation language<select value={language} onChange={(event) => setLanguage(event.target.value as Language)}><option>English</option><option>Hindi</option><option>Kannada</option></select></label>
          <div className="voice-control-main">
            <button className={`voice-mic ${recordingState === 'recording' ? 'recording' : ''}`} onClick={() => recordingState === 'recording' ? stopRecording() : void startRecording()} disabled={recordingState === 'requesting' || recordingState === 'unavailable'} aria-label={recordingState === 'recording' ? 'Stop local recording' : 'Request microphone access'}>
              {recordingState === 'recording' ? <Pause size={23} /> : <Mic size={23} />}
            </button>
            <strong>{recordingState === 'recording' ? 'Recording locally' : recordingState === 'requesting' ? 'Waiting for permission' : recordingState === 'unavailable' ? 'Microphone unavailable' : 'Ready when you are'}</strong>
            <span>{stateText[recordingState]}</span>
          </div>
          {recordingError && <p className="voice-error" role="alert">{recordingError}</p>}
          <Button variant="secondary" className="voice-record-button" disabled={recordingState === 'requesting' || recordingState === 'unavailable'} onClick={() => recordingState === 'recording' ? stopRecording() : void startRecording()}>
            {recordingState === 'recording' ? 'Stop local recording' : recordingState === 'requesting' ? 'Requesting access…' : 'Request microphone access'} <AudioLines size={15} />
          </Button>
          <p className="voice-local-note">Recording remains in memory for playback and is cleared when you leave this page.</p>
        </div>
      </Panel>
      <Panel title="Live transcript">
        <div className="voice-transcript"><EmptyState title="Live transcription unavailable" detail="No speech-to-text service is connected. Text will not be inferred from local audio." /></div>
      </Panel>
    </div>
    <div className="voice-layout voice-detail-grid">
      <Panel title="Agent response · Demo preview">
        <div className="voice-response"><Status>Preview</Status><p>There are {formatINR(summary.expectedReceipts)} in expected receipts in this synthetic scenario. This amount is counted once in the cash flow forecast.</p><small>Simulated response · no AI or speech service was contacted.</small></div>
      </Panel>
      <Panel title="Local audio playback">
        <div className="voice-playback">{audioUrl ? <audio controls src={audioUrl} aria-label="Locally recorded audio playback" /> : <EmptyState title="No local recording" detail="A recording will be available here only after microphone access is granted." />}</div>
      </Panel>
    </div>
    <Panel title="Conversation history"><EmptyState title="No saved voice conversations" detail="Transcripts and voice history are unavailable because no speech service is connected." /></Panel>
  </div>
}
