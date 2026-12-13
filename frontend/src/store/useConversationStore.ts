import { create } from 'zustand'
import { localConversationService } from '../services/localConversationService'
import type { ConversationMessage, ConversationRole, DemoConversation } from '../types'

interface ConversationStore {
  conversations: DemoConversation[]
  activeConversationId: string | null
  loading: boolean
  error: string | null
  hydrate: () => Promise<void>
  createConversation: () => Promise<string>
  setActiveConversation: (id: string | null) => void
  appendMessage: (id: string, role: ConversationRole, text: string) => Promise<void>
  renameConversation: (id: string, title: string) => Promise<void>
  deleteConversation: (id: string) => Promise<void>
}

let fallbackId = 0

function createId(prefix: string) {
  return globalThis.crypto?.randomUUID?.() ?? `${prefix}-${Date.now()}-${++fallbackId}`
}

function titleFromMessage(text: string) {
  const normalized = text.replace(/\s+/g, ' ').trim()
  return normalized.length > 42 ? `${normalized.slice(0, 39)}...` : normalized
}

function withMessage(conversation: DemoConversation, message: ConversationMessage): DemoConversation {
  const title = conversation.title === 'New conversation' && message.role === 'user'
    ? titleFromMessage(message.text)
    : conversation.title
  return {
    ...conversation,
    title,
    messages: [...conversation.messages, message],
    updatedAt: message.createdAt,
  }
}

export const useConversationStore = create<ConversationStore>((set, get) => ({
  conversations: [],
  activeConversationId: null,
  loading: false,
  error: null,
  hydrate: async () => {
    set({ loading: true, error: null })
    try {
      const conversations = await localConversationService.list()
      set(({ activeConversationId }) => ({
        conversations,
        activeConversationId: conversations.some((item) => item.id === activeConversationId) ? activeConversationId : null,
      }))
    } catch (error) {
      set({ error: error instanceof Error ? error.message : 'Unable to load saved demo conversations.' })
      throw error
    } finally {
      set({ loading: false })
    }
  },
  createConversation: async () => {
    const now = new Date().toISOString()
    const conversation: DemoConversation = {
      id: createId('conversation'),
      title: 'New conversation',
      messages: [],
      createdAt: now,
      updatedAt: now,
    }
    await localConversationService.save(conversation)
    set(({ conversations }) => ({
      conversations: [conversation, ...conversations.filter((item) => item.id !== conversation.id)],
      activeConversationId: conversation.id,
      error: null,
    }))
    return conversation.id
  },
  setActiveConversation: (id) => set({ activeConversationId: id }),
  appendMessage: async (id, role, text) => {
    const conversation = get().conversations.find((item) => item.id === id)
    if (!conversation) throw new Error('The selected conversation is no longer available.')
    const message = {
      id: createId('message'),
      role,
      text,
      createdAt: new Date().toISOString(),
    }
    const updated = withMessage(conversation, message)
    await localConversationService.save(updated)
    set(({ conversations }) => ({
      conversations: [updated, ...conversations.filter((item) => item.id !== id)],
      error: null,
    }))
  },
  renameConversation: async (id, title) => {
    const conversation = get().conversations.find((item) => item.id === id)
    if (!conversation) throw new Error('The selected conversation is no longer available.')
    const normalized = title.trim()
    if (!normalized) throw new Error('Conversation titles cannot be empty.')
    const updated = { ...conversation, title: normalized, updatedAt: new Date().toISOString() }
    await localConversationService.save(updated)
    set(({ conversations }) => ({
      conversations: [updated, ...conversations.filter((item) => item.id !== id)],
      error: null,
    }))
  },
  deleteConversation: async (id) => {
    await localConversationService.delete(id)
    set(({ conversations, activeConversationId }) => ({
      conversations: conversations.filter((item) => item.id !== id),
      activeConversationId: activeConversationId === id ? null : activeConversationId,
      error: null,
    }))
  },
}))
