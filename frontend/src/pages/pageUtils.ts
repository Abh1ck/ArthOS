export const shortDate = (date: string) => new Date(`${date}T12:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })

export const suggestedPrompts = ['How much cash will I have next week?', 'Which customers should I follow up with?', 'Summarize my payment mix', 'What needs my attention today?']
