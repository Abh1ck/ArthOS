// @vitest-environment jsdom
import { beforeEach, describe, expect, it } from 'vitest'
import { useConversationStore } from './useConversationStore'

beforeEach(() => {
  localStorage.removeItem('arthos-demo-conversations')
  useConversationStore.setState({ conversations: [], activeConversationId: null, loading: false, error: null })
})

describe('demo conversation history', () => {
  it('creates stable records and automatically titles the first user message', async () => {
    const id = await useConversationStore.getState().createConversation()
    await useConversationStore.getState().appendMessage(id, 'user', 'How much cash will I have next week?')
    await useConversationStore.getState().appendMessage(id, 'assistant', 'Demo preview only.')

    const conversation = useConversationStore.getState().conversations[0]
    expect(conversation.id).toBe(id)
    expect(conversation.title).toBe('How much cash will I have next week?')
    expect(conversation.messages).toHaveLength(2)
    expect(new Set(conversation.messages.map((message) => message.id)).size).toBe(2)
  })

  it('restores persisted conversations and removes deleted records from storage', async () => {
    const id = await useConversationStore.getState().createConversation()
    await useConversationStore.getState().appendMessage(id, 'user', 'Show my cash forecast')
    useConversationStore.setState({ conversations: [], activeConversationId: null })

    await useConversationStore.getState().hydrate()
    expect(useConversationStore.getState().conversations[0].id).toBe(id)
    expect(useConversationStore.getState().activeConversationId).toBeNull()

    await useConversationStore.getState().deleteConversation(id)
    expect(useConversationStore.getState().conversations).toEqual([])
    expect(JSON.parse(localStorage.getItem('arthos-demo-conversations') ?? '[]')).toEqual([])
  })
})
