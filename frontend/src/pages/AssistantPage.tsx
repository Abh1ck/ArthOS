import { useEffect, useMemo, useRef, useState } from 'react'
import { format, isAfter, isToday, isYesterday, subDays } from 'date-fns'
import { toast } from 'sonner'
import {
  ArrowRight, Check, Clock3, FileImage, Languages, Mic, Paperclip, Pencil, Plus,
  Search, Send, Sparkles, Trash2, X,
} from 'lucide-react'
import { Button, EmptyState, Status } from '../components/ui'
import { useConversationStore } from '../store/useConversationStore'
import { useDemoStore } from '../store/useDemoStore'
import { formatINR, getCustomerName, getFinancialSummary } from '../lib/finance'
import type { DemoConversation } from '../types'
import { suggestedPrompts } from './pageUtils'

function messageForError(error: unknown) {
  return error instanceof Error ? error.message : 'Conversation storage is unavailable.'
}

function formatConversationTime(updatedAt: string) {
  const date = new Date(updatedAt)
  return isNaN(date.getTime()) ? 'Unknown time' : format(date, 'h:mm a')
}

function groupByDate(conversations: DemoConversation[]) {
  const now = new Date()
  const groups = new Map<string, DemoConversation[]>([
    ['Today', []],
    ['Yesterday', []],
    ['Previous 7 days', []],
    ['Older', []],
  ])

  for (const conversation of conversations) {
    const updatedAt = new Date(conversation.updatedAt)
    const label = isNaN(updatedAt.getTime())
      ? 'Older'
      : isToday(updatedAt)
        ? 'Today'
        : isYesterday(updatedAt)
          ? 'Yesterday'
          : isAfter(updatedAt, subDays(now, 7))
            ? 'Previous 7 days'
            : 'Older'
    groups.get(label)?.push(conversation)
  }

  return [...groups].filter(([, items]) => items.length > 0)
}

export function AssistantPage() {
  const [input, setInput] = useState('')
  const [attachment, setAttachment] = useState('')
  const [historyOpen, setHistoryOpen] = useState(false)
  const [search, setSearch] = useState('')
  const [renamingId, setRenamingId] = useState<string | null>(null)
  const [renameValue, setRenameValue] = useState('')
  const [deletingId, setDeletingId] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const fileInput = useRef<HTMLInputElement>(null)
  const data = useDemoStore((state) => state.data)
  const createApproval = useDemoStore((state) => state.createApproval)
  const conversations = useConversationStore((state) => state.conversations)
  const activeConversationId = useConversationStore((state) => state.activeConversationId)
  const loadingHistory = useConversationStore((state) => state.loading)
  const historyError = useConversationStore((state) => state.error)
  const hydrate = useConversationStore((state) => state.hydrate)
  const createConversation = useConversationStore((state) => state.createConversation)
  const setActiveConversation = useConversationStore((state) => state.setActiveConversation)
  const appendMessage = useConversationStore((state) => state.appendMessage)
  const renameConversation = useConversationStore((state) => state.renameConversation)
  const deleteConversation = useConversationStore((state) => state.deleteConversation)
  const summary = getFinancialSummary(data)
  const activeConversation = conversations.find((item) => item.id === activeConversationId)
  const messages = activeConversation?.messages ?? []
  const reminderInvoice = data.invoices.find((invoice) => invoice.status === 'Overdue')
  const reminderCustomer = reminderInvoice ? getCustomerName(data, reminderInvoice.customerId) : 'your customer'
  const reminderAmount = reminderInvoice ? reminderInvoice.amount - reminderInvoice.paidAmount : 0
  const filteredConversations = useMemo(() => {
    const query = search.trim().toLowerCase()
    return [...conversations]
      .filter((conversation) => !query
        || conversation.title.toLowerCase().includes(query)
        || conversation.messages.some((message) => message.text.toLowerCase().includes(query)))
      .sort((left, right) => right.updatedAt.localeCompare(left.updatedAt))
  }, [conversations, search])
  const conversationGroups = useMemo(() => groupByDate(filteredConversations), [filteredConversations])

  useEffect(() => {
    void hydrate().catch((error: unknown) => toast.error(`Conversation history could not be loaded: ${messageForError(error)}`))
  }, [hydrate])

  const startConversation = async () => {
    try {
      await createConversation()
      setInput('')
      setAttachment('')
      setHistoryOpen(false)
    } catch (error) {
      toast.error(`A new conversation could not be saved: ${messageForError(error)}`)
    }
  }

  const submit = async (prompt = input) => {
    const text = prompt.trim()
    if (!text || submitting) return
    setSubmitting(true)
    try {
      const conversationId = activeConversationId ?? await createConversation()
      const message = attachment ? `${text}\n\n[Demo attachment omitted; no file was uploaded or processed.]` : text
      await appendMessage(conversationId, 'user', message)
      await appendMessage(
        conversationId,
        'assistant',
        `Demo preview: based on synthetic records, cash balance is ${formatINR(summary.cashBalance)}, upcoming obligations are ${formatINR(summary.upcomingObligations)}, and expected receipts of ${formatINR(summary.expectedReceipts)} are counted once. That leaves a projected ${formatINR(summary.projectedShortage)} gap. Potential recovery is ${formatINR(summary.potentialRecovery)}. No live AI service was contacted.`,
      )
      setInput('')
      setAttachment('')
      if (fileInput.current) fileInput.current.value = ''
    } catch (error) {
      toast.error(`The demo response could not be saved: ${messageForError(error)}`)
    } finally {
      setSubmitting(false)
    }
  }

  const restoreConversation = (id: string) => {
    setActiveConversation(id)
    setInput('')
    setAttachment('')
    setHistoryOpen(false)
  }

  const saveRename = async (id: string) => {
    try {
      await renameConversation(id, renameValue)
      setRenamingId(null)
      toast.success('Conversation renamed in this browser')
    } catch (error) {
      toast.error(`Conversation could not be renamed: ${messageForError(error)}`)
    }
  }

  const confirmDelete = async () => {
    if (!deletingId) return
    try {
      await deleteConversation(deletingId)
      setDeletingId(null)
      toast.success('Conversation deleted from this browser')
    } catch (error) {
      toast.error(`Conversation could not be deleted: ${messageForError(error)}`)
    }
  }

  const deletingConversation = conversations.find((item) => item.id === deletingId)
  const lastAssistantMessageId = [...messages].reverse().find((message) => message.role === 'assistant')?.id

  return <div className={`assistant-page ${historyOpen ? 'history-visible' : ''}`}>
    {historyOpen && <>
      <button className="assistant-history-backdrop" aria-label="Close conversation history" onClick={() => setHistoryOpen(false)} />
      <aside className="assistant-history" id="conversation-history" aria-label="Conversation history">
        <div className="assistant-history-header">
          <strong>Conversations</strong>
          <button className="icon-button history-close" aria-label="Close conversation history" onClick={() => setHistoryOpen(false)}><X size={16} /></button>
        </div>
        <Button className="history-new-button" variant="secondary" onClick={() => void startConversation()}><Plus size={14} /> New conversation</Button>
        <label className="history-search"><Search size={14} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search conversations" aria-label="Search conversations" /></label>
        <div className="assistant-history-list">
          {loadingHistory
            ? <EmptyState title="Loading history" detail="Reading saved demo conversations from this browser." />
            : historyError
              ? <EmptyState title="History is unavailable" detail={historyError} />
              : conversationGroups.length
                ? conversationGroups.map(([label, items]) => <section className="history-group" key={label}>
                  <h3>{label}</h3>
                  {items.map((conversation) => <article className={`history-item ${conversation.id === activeConversationId ? 'selected' : ''}`} key={conversation.id}>
                    {renamingId === conversation.id
                      ? <form className="history-rename-form" onSubmit={(event) => { event.preventDefault(); void saveRename(conversation.id) }}>
                        <input autoFocus aria-label="Conversation title" value={renameValue} onChange={(event) => setRenameValue(event.target.value)} />
                        <button className="history-action" type="submit" aria-label="Save conversation title"><Check size={14} /></button>
                        <button className="history-action" type="button" aria-label="Cancel rename" onClick={() => setRenamingId(null)}><X size={14} /></button>
                      </form>
                      : <button className="history-conversation" aria-pressed={conversation.id === activeConversationId} onClick={() => restoreConversation(conversation.id)}>
                        <strong>{conversation.title}</strong>
                        <span>{formatConversationTime(conversation.updatedAt)}</span>
                      </button>}
                    {renamingId !== conversation.id && <div className="history-item-actions">
                      <button className="history-action" aria-label={`Rename ${conversation.title}`} onClick={() => { setRenamingId(conversation.id); setRenameValue(conversation.title) }}><Pencil size={13} /></button>
                      <button className="history-action" aria-label={`Delete ${conversation.title}`} onClick={() => setDeletingId(conversation.id)}><Trash2 size={13} /></button>
                    </div>}
                  </article>)}
                </section>)
                : <EmptyState
                  title={search.trim() ? 'No conversations found' : 'No saved conversations'}
                  detail={search.trim() ? 'Try another phrase or clear your search.' : 'Start a demo conversation to see it saved here.'}
                />}
        </div>
        <p className="history-disclaimer">Synthetic demo messages are stored only in this browser.</p>
      </aside>
    </>}
    <section className="assistant-workspace">
      <div className="assistant-toolbar">
        <div><span className="assistant-state" /><span>ArthOS Assistant</span><span className="preview-tag">DEMO PREVIEW</span></div>
        <div className="assistant-toolbar-actions">
          <button className="button button-secondary" aria-expanded={historyOpen} aria-controls={historyOpen ? 'conversation-history' : undefined} onClick={() => setHistoryOpen((open) => !open)}>History <Clock3 size={13} /></button>
          <button className="button button-secondary" aria-label="New conversation" onClick={() => void startConversation()}>New conversation <Plus size={14} /></button>
        </div>
      </div>
      <div className={`assistant-body ${messages.length ? 'has-messages' : ''}`}>
        {messages.length === 0
          ? <div className="assistant-welcome"><div className="assistant-symbol"><Sparkles size={22} /></div><div className="eyebrow">YOUR FINANCIAL EMPLOYEE</div><h1>Good morning, {data.merchant.owner.trim().split(/\s+/)[0] || 'there'}.</h1><p>What would you like to understand about your business today?</p><div className="prompt-grid">{suggestedPrompts.map((prompt) => <button key={prompt} onClick={() => void submit(prompt)}>{prompt}<ArrowRight size={14} /></button>)}</div></div>
          : <div className="message-list" aria-live="polite">{messages.map((message) => <div className={`chat-message ${message.role}`} key={message.id}><span className="chat-avatar">{message.role === 'assistant' ? <Sparkles size={15} /> : 'RS'}</span><div><span className="chat-role">{message.role === 'assistant' ? 'ArthOS · Demo preview' : 'You'}</span><p>{message.text}</p>{message.role === 'assistant' && message.id === lastAssistantMessageId && <><div className="agent-timeline"><strong>Agent activity · simulated</strong><div><span className="timeline-check"><Check size={11} /></span><span><b>Finance Manager</b><small>Reviewed cash and upcoming obligations</small></span><Status>Preview</Status></div><div><span className="timeline-check"><Check size={11} /></span><span><b>Payment Recovery</b><small>Identified potential recovery opportunities</small></span><Status>Preview</Status></div></div><div className="result-inline"><strong>Cash forecast result</strong><span>{formatINR(summary.projectedShortage)} projected gap</span><small>{formatINR(summary.expectedReceipts)} expected receipts counted once · synthetic data</small></div><div className="assistant-approval-card"><div><strong>Suggested action · approval required</strong><p>Prepare a reminder draft for {reminderCustomer}. No message will be sent.</p></div><Button variant="secondary" disabled={!reminderInvoice} onClick={() => { if (!reminderInvoice) return; createApproval('Send payment reminder', `Assistant draft for ${reminderCustomer} · ${reminderInvoice.id} · simulated preview`, reminderAmount); toast.success('Draft added to Approval Center; no message sent') }}>Add for approval</Button></div></>}</div></div>)}</div>}
        <div className="assistant-composer-wrap"><div className="assistant-capabilities"><span><Sparkles size={13} /> Demo preview</span><span><Clock3 size={13} /> {data.activities.length} recent agent activities</span><span><Languages size={13} /> English</span></div><div className="assistant-composer">
          {attachment && <div className="attachment-chip"><FileImage size={14} />{attachment}<button onClick={() => setAttachment('')} aria-label="Remove attachment"><X size={13} /></button></div>}
          <textarea value={input} onChange={(event) => setInput(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); void submit() } }} placeholder="Ask anything about your finances..." rows={2} aria-label="Message ArthOS" />
          <div className="composer-controls"><div><input ref={fileInput} className="visually-hidden" type="file" accept="image/*,.pdf,.csv" onChange={(event) => setAttachment(event.target.files?.[0]?.name ?? '')} /><button className="icon-button" onClick={() => fileInput.current?.click()} aria-label="Attach file"><Paperclip size={17} /></button><button className="icon-button" onClick={() => toast.info('Speech input is unavailable in this demo')} aria-label="Voice input unavailable" title="Speech input unavailable"><Mic size={17} /></button><span className="language-control"><Languages size={14} /><select aria-label="Assistant language"><option>English</option><option>Hindi</option><option>Kannada</option></select></span></div><button className="send-button" onClick={() => void submit()} aria-label="Send message" disabled={!input.trim() || submitting}><Send size={16} /></button></div>
        </div>
        <div className="composer-disclaimer">Demo preview only. Messages are stored in this browser; do not enter sensitive information. No external AI or speech service is connected.</div></div>
      </div>
    </section>
    {deletingConversation && <div className="dialog-backdrop" role="presentation" onClick={() => setDeletingId(null)}><section className="dialog" role="alertdialog" aria-modal="true" aria-labelledby="delete-conversation-title" onClick={(event) => event.stopPropagation()}><div className="eyebrow">LOCAL DEMO HISTORY</div><h2 id="delete-conversation-title">Delete this conversation?</h2><p>{deletingConversation.title} and its messages will be removed from this browser.</p><div className="dialog-actions"><Button variant="secondary" onClick={() => setDeletingId(null)}>Cancel</Button><Button variant="danger" onClick={() => void confirmDelete()}>Delete conversation</Button></div></section></div>}
  </div>
}
