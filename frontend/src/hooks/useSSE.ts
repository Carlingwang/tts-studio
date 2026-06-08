import { useEffect, useRef, useState, useCallback } from 'react'

export interface SSEState {
  status: 'idle' | 'connecting' | 'open' | 'closed' | 'error'
  lastEvent: MessageEvent | null
  retryCount: number
}

export function useSSE(url: string | null, enabled: boolean) {
  const [state, setState] = useState<SSEState>({
    status: 'idle',
    lastEvent: null,
    retryCount: 0,
  })
  const esRef = useRef<EventSource | null>(null)
  const listenersRef = useRef<Map<string, (e: MessageEvent) => void>>(new Map())

  const on = useCallback((event: string, handler: (e: MessageEvent) => void) => {
    listenersRef.current.set(event, handler)
  }, [])

  const off = useCallback((event: string) => {
    listenersRef.current.delete(event)
  }, [])

  useEffect(() => {
    if (!url || !enabled) return

    setState(s => ({ ...s, status: 'connecting' }))
    const es = new EventSource(url)
    esRef.current = es

    es.onopen = () => {
      setState(s => ({ ...s, status: 'open', retryCount: 0 }))
    }

    es.onmessage = (e) => {
      setState(s => ({ ...s, lastEvent: e }))
      const handler = listenersRef.current.get('message')
      if (handler) handler(e)
    }

    es.onerror = () => {
      if (es.readyState === EventSource.CLOSED) {
        setState(s => ({ ...s, status: 'closed' }))
      } else {
        setState(s => ({ ...s, status: 'error', retryCount: s.retryCount + 1 }))
      }
    }

    // Register typed event listeners
    const typedEvents = ['progress', 'chunk_completed', 'task_completed', 'task_failed']
    typedEvents.forEach(event => {
      es.addEventListener(event, ((e: MessageEvent) => {
        setState(s => ({ ...s, lastEvent: e }))
        const handler = listenersRef.current.get(event)
        if (handler) handler(e)
      }) as EventListener)
    })

    return () => {
      es.close()
      esRef.current = null
    }
  }, [url, enabled])

  const close = useCallback(() => {
    esRef.current?.close()
    setState(s => ({ ...s, status: 'closed' }))
  }, [])

  return { ...state, on, off, close }
}
