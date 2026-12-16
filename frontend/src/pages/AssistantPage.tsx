import { useEffect, useMemo, useRef, useState } from 'react'
import { format, isAfter, isToday, isYesterday, subDays } from 'date-fns'
import { toast } from 'sonner'
import {
  ArrowRight,
  Check,
  Clock3,
  Languages,
  Mic,
  Paperclip,
  Pencil,
  Plus,
  Search,
  Send,
  Sparkles,
  Trash2,
  X,
} from 'lucide-react'
import { Button, EmptyState } from '../components/ui'
import { Link } from 'react-router-dom'
import { chat, request, useApi, type Me, type Page, type Run } from '../services/api'
import type { Language } from '../types'
type Conversation = {
  id: string
  title: string
  updated_at: string
  messages: { id: string; role: string; content: string }[]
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

export function AssistantPage() {
  const [input, setInput] = useState('')
  const [language, setLanguage] = useState<Language>()
  const [mode, setMode] = useState('Synthetic demo')
  const [activeConversationId, setActiveConversation] = useState<string>()
  const end = useRef<HTMLDivElement>(null)
  const [historyOpen, setHistoryOpen] = useState(false)
  const [search, setSearch] = useState('')
  const [renamingId, setRenamingId] = useState<string | null>(null)
  const [renameValue, setRenameValue] = useState('')
  const [deletingId, setDeletingId] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const me = useApi<Me>('/me')
  const activity = useApi<Run[]>('/activity')
  const history = useApi<Page<Conversation>>('/conversations?page_size=100')
  const conversations = useMemo(() => history.data?.items ?? [], [history.data])
  const loadingHistory = history.isLoading
  const historyError = history.error?.message
  const messages = conversations.find((c) => c.id === activeConversationId)?.messages ?? []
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
    setInput('')
    setHistoryOpen(false)
    setMode('Synthetic demo')
  }
  const submit = async (prompt = input) => {
    if (!prompt.trim() || submitting) return
    setSubmitting(true)
    try {
      const reply = await chat(prompt, language, activeConversationId)
      setActiveConversation(reply.conversation_id)
      setMode(reply.mode)
      setInput('')
      const refreshed = await history.refetch()
      if (refreshed.error) toast.error('Saved. Retry loading history.')
    } catch (e) {
      toast.error(messageForError(e))
    } finally {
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
    setInput('')

    setHistoryOpen(false)
  }

  const saveRename = async (id: string) => {
    try {
      await renameConversation(id, renameValue)
      setRenamingId(null)
      toast.success('Conversation renamed in the demo database')
    } catch (error) {
      toast.error(`Conversation could not be renamed: ${messageForError(error)}`)
    }
  }

  const confirmArchive = async () => {
    if (!deletingId) return
    try {
      await deleteConversation(deletingId)
      setDeletingId(null)
      toast.success('Conversation archived in the demo database')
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
            aria-label="Close conversation history"
            onClick={() => setHistoryOpen(false)}
          />
          <aside className="assistant-history" id="conversation-history" aria-label="Conversation history">
            <div className="assistant-history-header">
              <strong>Conversations</strong>
              <button
                className="icon-button history-close"
                aria-label="Close conversation history"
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
              <Plus size={14} /> New conversation
            </Button>
            <label className="history-search">
              <Search size={14} />
              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search conversations"
                aria-label="Search conversations"
              />
            </label>
            <div className="assistant-history-list">
              {loadingHistory ? (
                <EmptyState
                  title="Loading history"
                  detail="Reading saved demo conversations from the demo database."
                />
              ) : historyError ? (
                <EmptyState title="History is unavailable" detail={historyError} />
              ) : conversationGroups.length ? (
                conversationGroups.map(([label, items]) => (
                  <section className="history-group" key={label}>
                    <h3>{label}</h3>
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
                              aria-label="Conversation title"
                              value={renameValue}
                              onChange={(event) => setRenameValue(event.target.value)}
                            />
                            <button
                              className="history-action"
                              type="submit"
                              aria-label="Save conversation title"
                            >
                              <Check size={14} />
                            </button>
                            <button
                              className="history-action"
                              type="button"
                              aria-label="Cancel rename"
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
                  detail={
                    search.trim()
                      ? 'Try another phrase or clear your search.'
                      : 'Start a demo conversation to see it saved here.'
                  }
                />
              )}
            </div>
            <p className="history-disclaimer">
              Synthetic demo messages are stored only in the demo database.
            </p>
          </aside>
        </>
      )}
      <section className="assistant-workspace">
        <div className="assistant-toolbar">
          <div>
            <span className="assistant-state" />
            <span>ArthOS Assistant</span>
            <span className="preview-tag">{submitting ? 'Running agents…' : mode}</span>
          </div>
          <div className="assistant-toolbar-actions">
            <button
              className="button button-secondary"
              aria-expanded={historyOpen}
              aria-controls={historyOpen ? 'conversation-history' : undefined}
              onClick={() => setHistoryOpen((open) => !open)}
            >
              History <Clock3 size={13} />
            </button>
            <button
              className="button button-secondary"
              aria-label="New conversation"
              onClick={() => void startConversation()}
            >
              New conversation <Plus size={14} />
            </button>
          </div>
        </div>
        <div className={`assistant-body ${messages.length ? 'has-messages' : ''}`}>
          {messages.length === 0 ? (
            <div className="assistant-welcome">
              <div className="assistant-symbol">
                <Sparkles size={22} />
              </div>
              <div className="eyebrow">YOUR FINANCIAL EMPLOYEE</div>
              <h1>Good morning, {me.data?.merchant.owner_name?.trim().split(/\s+/)[0] || 'there'}.</h1>
              <p>What would you like to understand about your business today?</p>
              <div className="prompt-grid">
                {suggestedPrompts.map((prompt) => (
                  <button key={prompt} onClick={() => void submit(prompt)}>
                    {prompt}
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
                    {message.role === 'assistant' ? <Sparkles size={15} /> : 'You'}
                  </span>
                  <div>
                    <span className="chat-role">
                      {message.role === 'assistant' ? 'ArthOS · Synthetic' : 'You'}
                    </span>
                    <p>{message.content}</p>
                    {message.role === 'assistant' && message.id === lastAssistantMessageId && (
                      <>
                        <div className="assistant-approval-card">
                          <div>
                            <strong>Human review required</strong>
                            <p>Choose an overdue invoice to prepare an unsent reminder.</p>
                          </div>
                          <Link className="button button-secondary" to="/recovery">
                            Draft reminder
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
            <div className="assistant-capabilities">
              <Link to="/reports">
                <Clock3 size={13} /> {activity.data?.length ?? 0} recent agent runs
              </Link>
              <span>{submitting ? 'Analyzing…' : mode}</span>
              {historyError && <button onClick={() => void history.refetch()}>Retry history</button>}
            </div>
            <div className="assistant-composer">
              <textarea
                maxLength={2000}
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter' && !event.shiftKey) {
                    event.preventDefault()
                    void submit()
                  }
                }}
                placeholder="Ask anything about your finances..."
                rows={2}
                aria-label="Message ArthOS"
              />
              <div className="composer-controls">
                <div>
                  <Link to="/security" className="icon-button" aria-label="Analyze receipt">
                    <Paperclip size={17} />
                  </Link>
                  <Link className="icon-button" to="/voice" aria-label="Voice input">
                    <Mic size={17} />
                  </Link>
                  <span className="language-control">
                    <Languages size={14} />
                    <select
                      aria-label="Assistant language"
                      value={language ?? ''}
                      onChange={(e) => setLanguage((e.target.value || undefined) as Language | undefined)}
                    >
                      <option value="">Auto</option>
                      <option>English</option>
                      <option>Hindi</option>
                      <option>Kannada</option>
                    </select>
                  </span>
                </div>
                <button
                  className="send-button"
                  onClick={() => void submit()}
                  aria-label="Send message"
                  disabled={!input.trim() || submitting}
                >
                  <Send size={16} />
                </button>
              </div>
            </div>
            <div className="composer-disclaimer">
              Saved in the demo database. Configured Gemini may process questions. Avoid sensitive
              information.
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
            <div className="eyebrow">DEMO HISTORY</div>
            <h2 id="delete-conversation-title">Archive this conversation?</h2>
            <p>{deletingConversation.title} and its messages will be archived in the demo database.</p>
            <div className="dialog-actions">
              <Button variant="secondary" onClick={() => setDeletingId(null)}>
                Cancel
              </Button>
              <Button variant="danger" onClick={() => void confirmArchive()}>
                Archive conversation
              </Button>
            </div>
          </section>
        </div>
      )}
    </div>
  )
}
