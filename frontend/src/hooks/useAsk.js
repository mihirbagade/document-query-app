import { useCallback, useEffect, useRef, useState } from 'react'
import { askDocuments } from '../api.js'

const IDLE = { status: 'idle', question: null, data: null, error: null }

/** Asks for an AI answer on demand, not while typing: each answer is a paid request. */
export function useAsk() {
  const [state, setState] = useState(IDLE)
  const controller = useRef(null)

  const ask = useCallback(async (question, documentIds) => {
    controller.current?.abort()
    const current = new AbortController()
    controller.current = current
    setState({ status: 'loading', question, data: null, error: null })
    try {
      const data = await askDocuments({ question, documentIds }, current.signal)
      if (!current.signal.aborted) setState({ status: 'done', question, data, error: null })
    } catch (error) {
      if (!current.signal.aborted) setState({ status: 'error', question, data: null, error })
    }
  }, [])

  const reset = useCallback(() => {
    controller.current?.abort()
    setState(IDLE)
  }, [])

  useEffect(() => () => controller.current?.abort(), [])

  return { ...state, ask, reset }
}
