import { useTranscript } from '../components/useTranscript'
import { stopVoice } from '../services/speech'
import { Mark } from '../components/Marks'
import { MunshiMark, Working, ExecutionLine } from '../components/Team'
import { ReplyDetails } from '../components/ReplyDetails'
import type { ReplyLanguage } from '../services/sarvam'
import { VoiceControls } from '../components/VoiceControls'
import { t } from '../i18n'
import { useEffect, useMemo, useRef, useState } from 'react'
import { format, isAfter, isToday, isYesterday, subDays } from 'date-fns'
import { toast } from 'sonner'
import {
  ArrowRight,
  Check,
  Clock3,
  Languages,
  AudioLines,
  Paperclip,
  Pencil,
  Plus,
  Search,
  Send,

  Trash2,
  X,
} from 'lucide-react'
import { Button, EmptyState } from '../components/ui'
import { Link } from 'react-router-dom'
import { chat, request, useApi, type Me, type Page, type Run } from '../services/api'
type Conversation = {
  id: string
  title: string
  updated_at: string
  messages: { id: string; role: string; content: string; language: ReplyLanguage; executions?: import('../services/work').Execution[]; details?: string[] }[]
}
import { suggestedPrompts } from './pageUtils'

function messageForError(error: unknown) {
  return error instanceof Error ? error.message : 'Conversation storage is unavailable.'
}

function formatConversationTime(updated_at: string) {
  const date = new Date(updated_at)
  return isNaN(date.getTime()) ? 'Unknown time' : format(date, 'h:mm a')
}

function groupByDate(conversations: Conversation[]) {
  const now = new Date()
  const groups = new Map<string, Conversation[]>([
    ['Today', []],
    ['Yesterday', []],
    ['Previous 7 days', []],
    ['Older', []],
  ])

  for (const conversation of conversations) {
    const updated_at = new Date(conversation.updated_at)
    const label = isNaN(updated_at.getTime())
      ? 'Older'
      : isToday(updated_at)
        ? 'Today'
        : isYesterday(updated_at)
          ? 'Yesterday'
          : isAfter(updated_at, subDays(now, 7))
            ? 'Previous 7 days'
            : 'Older'
    groups.get(label)?.push(conversation)
  }

  return [...groups].filter(([, items]) => items.length > 0)
}

import { chooseThread, thread, command } from '../services/munshi'
import { useLocale } from '../i18n'
export function AssistantPage() {
  const [autoId, setAutoId] = useState<string>()
  const [listening, setListening] = useState(false)
  const [detected, setDetected] = useState<ReplyLanguage>()
  const [input, setInput] = useState('')
  const [language, setLanguage] = useState<ReplyLanguage>()
  const [mode, setMode] = useState('Ready')
  const activeConversationId = thread((s) => s.id),
    setActiveConversation = chooseThread,
    preferred = useLocale((s) => s.language)
  const end = useRef<HTMLDivElement>(null)
  const [historyOpen, setHistoryOpen] = useState(false)
  const [search, setSearch] = useState('')
  const [renamingId, setRenamingId] = useState<string | null>(null)
  const [renameValue, setRenameValue] = useState('')
  const [deletingId, setDeletingId] = useState<string | null>(null)
  const pending = useRef(false)
  const [submitting, setSubmitting] = useState(false)
  const me = useApi<Me>('/me')
  const activity = useApi<Run[]>('/activity')
  const history = useApi<Page<Conversation>>('/conversations?page_size=100')
  const conversations = useMemo(() => history.data?.items ?? [], [history.data])
  const loadingHistory = history.isLoading
  const historyError = history.error?.message
  const messages = conversations.find((c) => c.id === activeConversationId)?.messages ?? []
  const transcript = useTranscript(input, listening)
  useEffect(() => {
    end.current?.scrollIntoView?.({ block: 'nearest' })
  }, [messages.length, activeConversationId])
  const filteredConversations = useMemo(() => {
    const query = search.trim().toLowerCase()
    return [...conversations]
      .filter(
        (conversation) =>
          !query ||
          conversation.title.toLowerCase().includes(query) ||
          conversation.messages.some((message) => message.content.toLowerCase().includes(query)),
      )
      .sort((left, right) => right.updated_at.localeCompare(left.updated_at))
  }, [conversations, search])
  const conversationGroups = useMemo(() => groupByDate(filteredConversations), [filteredConversations])

  const startConversation = () => {
    setActiveConversation(undefined)
    setDetected(undefined)
    setInput('')
    setHistoryOpen(false)
    setMode('Ready')
  }
  const submit = async (prompt = input) => {
    if (!prompt.trim() || pending.current || listening) return
    pending.current = true
    stopVoice()
    setSubmitting(true)
    try {
      if (command(prompt)) return
      const reply = await chat(prompt, language, activeConversationId, undefined, undefined, undefined, detected)
      setAutoId(reply.message_id)
      setActiveConversation(reply.conversation_id)
      setMode(reply.mode)
      setDetected(undefined)
      setInput('')
      const refreshed = await history.refetch()
      if (refreshed.error) toast.error('Saved. Retry loading history.')
    } catch (e) {
      toast.error(messageForError(e))
    } finally {
      pending.current = false
      setSubmitting(false)
    }
  }
  async function renameConversation(id: string, title: string) {
    await request('/conversations/' + id, { title }, 'PATCH')
    await history.refetch()
  }
  async function deleteConversation(id: string) {
    await request('/conversations/' + id + '/archive', {})
    if (id === activeConversationId) startConversation()
    await history.refetch()
  }
  const restoreConversation = (id: string) => {
    setActiveConversation(id)
    setDetected(undefined)
    setInput('')

    setHistoryOpen(false)
  }

  const saveRename = async (id: string) => {
    try {
      await renameConversation(id, renameValue)
      setRenamingId(null)
      toast.success(t('Saved'))
    } catch (error) {
      toast.error(`Conversation could not be renamed: ${messageForError(error)}`)
    }
  }

  const confirmArchive = async () => {
    if (!deletingId) return
    try {
      await deleteConversation(deletingId)
      setDeletingId(null)
      toast.success(t('Saved'))
    } catch (error) {
      toast.error(`Conversation could not be deleted: ${messageForError(error)}`)
    }
  }

  const deletingConversation = conversations.find((item) => item.id === deletingId)
  const lastAssistantMessageId = [...messages].reverse().find((message) => message.role === 'assistant')?.id

  return (
    <div className={`assistant-page ${historyOpen ? 'history-visible' : ''}`}>
      {historyOpen && (
        <>
          <button
            className="assistant-history-backdrop"
            aria-label={t('Close conversation history')}
            onClick={() => setHistoryOpen(false)}
          />
          <aside
            className="assistant-history"
            id="conversation-history"
            aria-label={t('Conversation history')}
          >
            <div className="assistant-history-header">
              <strong>{t('Conversations')}</strong>
              <button
                className="icon-button history-close"
                aria-label={t('Close conversation history')}
                onClick={() => setHistoryOpen(false)}
              >
                <X size={16} />
              </button>
            </div>
            <Button
              className="history-new-button"
              variant="secondary"
              onClick={() => void startConversation()}
            >
              <Plus size={14} /> {t('New conversation')}
            </Button>
            <label className="history-search">
              <Search size={14} />
              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder={t('Search conversations')}
                aria-label={t('Search conversations')}
              />
            </label>
            <div className="assistant-history-list">
              {loadingHistory ? (
                <EmptyState title="Loading history" detail="Loading…" />
              ) : historyError ? (
                <EmptyState title="History is unavailable" detail={historyError} />
              ) : conversationGroups.length ? (
                conversationGroups.map(([label, items]) => (
                  <section className="history-group" key={label}>
                    <h3>{t(label)}</h3>
                    {items.map((conversation) => (
                      <article
                        className={`history-item ${conversation.id === activeConversationId ? 'selected' : ''}`}
                        key={conversation.id}
                      >
                        {renamingId === conversation.id ? (
                          <form
                            className="history-rename-form"
                            onSubmit={(event) => {
                              event.preventDefault()
                              void saveRename(conversation.id)
                            }}
                          >
                            <input
                              autoFocus
                              aria-label={t('Conversation title')}
                              value={renameValue}
                              onChange={(event) => setRenameValue(event.target.value)}
                            />
                            <button
                              className="history-action"
                              type="submit"
                              aria-label={t('Save conversation title')}
                            >
                              <Check size={14} />
                            </button>
                            <button
                              className="history-action"
                              type="button"
                              aria-label={t('Cancel rename')}
                              onClick={() => setRenamingId(null)}
                            >
                              <X size={14} />
                            </button>
                          </form>
                        ) : (
                          <button
                            className="history-conversation"
                            aria-pressed={conversation.id === activeConversationId}
                            onClick={() => restoreConversation(conversation.id)}
                          >
                            <strong>{conversation.title}</strong>
                            <span>{formatConversationTime(conversation.updated_at)}</span>
                          </button>
                        )}
                        {renamingId !== conversation.id && (
                          <div className="history-item-actions">
                            <button
                              className="history-action"
                              aria-label={`Rename ${conversation.title}`}
                              onClick={() => {
                                setRenamingId(conversation.id)
                                setRenameValue(conversation.title)
                              }}
                            >
                              <Pencil size={13} />
                            </button>
                            <button
                              className="history-action"
                              aria-label={`Archive ${conversation.title}`}
                              onClick={() => setDeletingId(conversation.id)}
                            >
                              <Trash2 size={13} />
                            </button>
                          </div>
                        )}
                      </article>
                    ))}
                  </section>
                ))
              ) : (
                <EmptyState
                  title={search.trim() ? 'No conversations found' : 'No saved conversations'}
                  detail={search.trim() ? 'Try another phrase or clear your search.' : 'New conversation'}
                />
              )}
            </div>
            <p className="history-disclaimer">{t('History')}</p>
          </aside>
        </>
      )}
      <section className="assistant-workspace">
        <div className="assistant-toolbar">
          <div>
            <MunshiMark size={30} />
            <span>Munshi</span>
            <span className="preview-tag">{t(submitting ? 'Processing' : mode)}</span>
          </div>
          <div className="assistant-toolbar-actions">
            <button
              className="button button-secondary"
              aria-expanded={historyOpen}
              aria-controls={historyOpen ? 'conversation-history' : undefined}
              onClick={() => setHistoryOpen((open) => !open)}
            >
              {t('History')} <Clock3 size={13} />
            </button>
            <button
              className="button button-secondary"
              aria-label={t('New conversation')}
              onClick={() => void startConversation()}
            >
              {t('New conversation')} <Plus size={14} />
            </button>
          </div>
        </div>
        <div className={`assistant-body ${messages.length ? 'has-messages' : ''}`}>
          {messages.length === 0 ? (
            <div className="assistant-welcome">
              <div className="assistant-symbol">
                <MunshiMark size={52} />
              </div>
              <div className="eyebrow">Munshi</div>
              <h1>
                {t('Welcome')}, {me.data?.merchant.owner_name?.trim().split(/\s+/)[0] || 'there'}.
              </h1>
              <p>{t('Hello! What would you like to do for your business today?')}</p>
              <div className="prompt-grid">
                {suggestedPrompts.map((prompt) => (
                  <button key={prompt} onClick={() => void submit(t(prompt))}>
                    {t(prompt)}
                    <ArrowRight size={14} />
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="message-list" aria-live="polite">
              {messages.map((message) => (
                <div className={`chat-message ${message.role}`} key={message.id}>
                  <span className="chat-avatar">
                    {message.role === 'assistant' ? <Mark size={32} /> : t('You')}
                  </span>
                  <div>
                    <span className="chat-role">{message.role === 'assistant' ? 'Munshi' : t('You')}</span>
                    <p>{message.content}</p>
                    <ExecutionLine runs={message.executions} />
                    <ReplyDetails rows={message.details} />
                    {message.role === 'assistant' && message.id === lastAssistantMessageId && /reminder|अनुस्मारक|ಜ್ಞಾಪನೆ/i.test(message.content) && (
                      <>
                        <div className="assistant-approval-card">
                          <div>
                            <strong>{t('Human review required')}</strong>
                            <p>{t('Choose an overdue invoice to prepare an unsent reminder.')}</p>
                          </div>
                          <Link className="button button-secondary" to="/recovery">
                            {t('Draft reminder')}
                          </Link>
                        </div>
                      </>
                    )}
                  </div>
                </div>
              ))}
              <div ref={end} />
            </div>
          )}
          <div className="assistant-composer-wrap">
            <Working surface="assistant" />
            <div className="assistant-capabilities">
              <Link to="/reports">
                <Clock3 size={13} /> {activity.data?.length ?? 0} {t('Recent agent activity')}
              </Link>
              <span>{t(submitting ? 'Processing' : mode)}</span>
              {historyError && <button onClick={() => void history.refetch()}>{t('Retry history')}</button>}
            </div>
            <div className="assistant-composer">
              <VoiceControls draft={input} autoId={autoId} language={preferred} recognition={language ?? 'Auto'}
                answer={messages.filter((m) => m.role === 'assistant').at(-1)}
                disabled={submitting} onBusy={setListening}
                onText={(text, lang) => { setInput(text); setDetected(lang) }} />
              <textarea ref={transcript}
                disabled={listening}
                maxLength={2000}
                value={input}
                onChange={(event) => { setDetected(undefined); setInput(event.target.value) }}
                onKeyDown={(event) => {
                  if (event.key === 'Enter' && !event.shiftKey && !event.repeat && !event.nativeEvent.isComposing) {
                    event.preventDefault()
                    void submit()
                  }
                }}
                placeholder={t('Ask anything about your finances...')}
                rows={2}
                aria-label={t('Message Munshi')}
              />
              <div className="composer-controls">
                <div>
                  <Link to="/security" className="icon-button" aria-label={t('Analyze receipt')}>
                    <Paperclip size={17} />
                  </Link>
                  <Link className="icon-button" to="/voice" aria-label={t('Voice input')}>
                    <AudioLines size={17} />
                  </Link>
                  <span className="language-control">
                    <Languages size={14} />
                    <select
                      aria-label={t('Assistant language')}
                      value={language ?? ''}
                      onChange={(e) => setLanguage((e.target.value || undefined) as ReplyLanguage | undefined)}
                    >
                      <option value="">{t('Auto')}</option>
                      <option value="Hinglish">{t('Hinglish')}</option>
                      <option value="English">{t('English')}</option>
                      <option value="Hindi">{t('Hindi')}</option>
                      <option value="Kannada">{t('Kannada')}</option>
                    </select>
                  </span>
                </div>
                <button
                  className="send-button"
                  onClick={() => void submit()}
                  aria-label={t('Send message')}
                  disabled={!input.trim() || submitting || listening}
                >
                  <Send size={16} />
                </button>
              </div>
            </div>
            <div className="composer-disclaimer">
              {t('Configured Gemini may process questions. Avoid sensitive information.')}
            </div>
          </div>
        </div>
      </section>
      {deletingConversation && (
        <div className="dialog-backdrop" role="presentation" onClick={() => setDeletingId(null)}>
          <section
            className="dialog"
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="delete-conversation-title"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="eyebrow">{t('History')}</div>
            <h2 id="delete-conversation-title">{t('Archive this conversation?')}</h2>
            <p>{deletingConversation.title}</p>
            <div className="dialog-actions">
              <Button variant="secondary" onClick={() => setDeletingId(null)}>
                {t('Cancel')}
              </Button>
              <Button variant="danger" onClick={() => void confirmArchive()}>
                {t('Archive conversation')}
              </Button>
            </div>
          </section>
        </div>
      )}
    </div>
  )
}
