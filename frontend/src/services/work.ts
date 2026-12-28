import { create } from 'zustand'

export type ChatSurface = 'assistant' | 'floating' | 'agent' | 'voice' | 'draft'
export type Execution = { agent: string; status: string }
export const useWork = create(() => ({
  jobs: {} as Record<string, { surface: ChatSurface; names: string[] }>,
  voice: '',
  result: '',
}))
