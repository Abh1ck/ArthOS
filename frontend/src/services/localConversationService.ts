import type { ConversationMessage, ConversationService, DemoConversation } from '../types'

const storageKey = 'arthos-demo-conversations'

function isConversationMessage(value: unknown): value is ConversationMessage {
  if (!value || typeof value !== 'object') return false
  const message = value as Record<string, unknown>
  return typeof message.id === 'string'
    && (message.role === 'user' || message.role === 'assistant')
    && typeof message.text === 'string'
    && typeof message.createdAt === 'string'
}

function isDemoConversation(value: unknown): value is DemoConversation {
  if (!value || typeof value !== 'object') return false
  const conversation = value as Record<string, unknown>
  return typeof conversation.id === 'string'
    && typeof conversation.title === 'string'
    && Array.isArray(conversation.messages)
    && conversation.messages.every(isConversationMessage)
    && typeof conversation.createdAt === 'string'
    && typeof conversation.updatedAt === 'string'
}

async function readConversations(): Promise<DemoConversation[]> {
  const stored = window.localStorage.getItem(storageKey)
  if (stored === null) return []

  let value: unknown
  try {
    value = JSON.parse(stored) as unknown
  } catch (error) {
    if (error instanceof SyntaxError) {
      throw new Error('Saved demo conversation history is not valid JSON.', { cause: error })
    }
    throw error
  }

  if (!Array.isArray(value) || !value.every(isDemoConversation)) {
    throw new Error('Saved demo conversation history has an unsupported format.')
  }
  return value
}

export const localConversationService: ConversationService = {
  list: readConversations,
  async save(conversation) {
    const conversations = await readConversations()
    const next = [conversation, ...conversations.filter((item) => item.id !== conversation.id)]
    window.localStorage.setItem(storageKey, JSON.stringify(next))
  },
  async delete(id) {
    const conversations = await readConversations()
    window.localStorage.setItem(storageKey, JSON.stringify(conversations.filter((item) => item.id !== id)))
  },
}
