import { useEffect, useRef } from 'react'

// Follow progressive corrections only during capture. Leave manual review and editing alone.
export function useTranscript(text: string, recording: boolean) {
  const field = useRef<HTMLTextAreaElement>(null)
  useEffect(() => {
    const node = field.current
    if (node && recording) node.scrollTop = node.scrollHeight
  }, [text, recording])
  return field
}
